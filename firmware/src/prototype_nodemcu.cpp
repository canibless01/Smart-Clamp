#if defined(ARDUINO_ARCH_ESP8266)
#include <Arduino.h>
#include <ESP8266WiFi.h>
#include <WiFiClientSecureBearSSL.h>
#include <ESP8266HTTPClient.h>
#include <LittleFS.h>
#include <sys/time.h>
#include "wire.hpp"
#include "current_sampler.hpp"
// Owner-supplied low-voltage prototype: OUT -> A0; relay IN -> D1 (GPIO5).
// NO/COM/NC remain unused. No supply-voltage, real watts, kWh or contact state is invented.
namespace {
DynamicJsonDocument cfg(6144);std::array<uint8_t,32> telemetry{},commandKey{};
std::string id,origin,ca,boot,profile;unsigned epoch=1,configEpoch=1;uint64_t sequence=0,commandSequence=0,clockFloor=0;
uint32_t lastSample=0,lastPublish=0,lastNetwork=0,onStarted=0,measuredUptime=0;uint64_t measuredUtc=0;bool measuredTrusted=false;uint64_t anchor=0;uint32_t anchorMs=0;
bool manifestQueued=false;bool measurementsAuthorized=false;uint32_t authorizationAt=0;
bool ready=false,trusted=false,outputOn=false,activeLow=true,adcVerified=false;double gain=0,currentLimit=0;
sc::CurrentSampler sampler;sc::CurrentWindow latest;
uint64_t utcMs(){return trusted?anchor+static_cast<uint32_t>(millis()-anchorMs):0;}
void relayOff(){digitalWrite(D1,activeLow?HIGH:LOW);outputOn=false;}
bool atomic(const String& path,const std::string& text,bool replace=false){
 if(!replace&&LittleFS.exists(path))return true;File f=LittleFS.open(path+".tmp","w");if(!f)return false;
 const bool ok=f.write(reinterpret_cast<const uint8_t*>(text.data()),text.size())==text.size();f.flush();f.close();return ok&&LittleFS.rename(path+".tmp",path);
}
void identity(JsonDocument& p,const char* kind){p["kind"]=kind;p["device_id"]=id;p["key_epoch"]=epoch;p["config_epoch"]=configEpoch;p["boot_id"]=boot;p["seq"]=++sequence;p["uptime_ms"]=millis();p["clock_quality"]=trusted?"trusted":"unknown";if(trusted)p["occurred_at_ms"]=utcMs();else p["occurred_at_ms"]=nullptr;}
bool enqueue(JsonDocument& p){
 unsigned count=0;auto dir=LittleFS.openDir("/queue");while(dir.next())++count;
 FSInfo info;LittleFS.info(info);if(count>=64||info.totalBytes-info.usedBytes<16384){relayOff();return false;}
 const auto bytes=sc::signJson(p.as<JsonVariantConst>(),telemetry,id,epoch);if(bytes.empty())return false;
 return atomic(String("/queue/")+boot.c_str()+"-"+String(static_cast<unsigned long>(sequence))+".json",bytes);
}
int request(const char* path,const std::string& body,std::string& reply){
 if(outputOn)return -1; // No blocking TLS while the bounded bench output is active.
 BearSSL::X509List anchors(ca.c_str());BearSSL::WiFiClientSecure tls;tls.setTrustAnchors(&anchors);tls.setTimeout(3000);
 HTTPClient http;http.setTimeout(3000);http.setFollowRedirects(HTTPC_DISABLE_FOLLOW_REDIRECTS);
 if(!http.begin(tls,(origin+"/api/v1"+path).c_str()))return -1;http.addHeader("Content-Type","application/json");
 int code=http.POST(String(body.c_str()));if(code>0&&http.getSize()>=0&&http.getSize()<=8192)reply=http.getString().c_str();http.end();sampler.reset();return code;
}
void flushOne(){
 auto dir=LittleFS.openDir("/queue");if(!dir.next())return;const String path=dir.fileName();File f=LittleFS.open(path,"r");if(!f)return;std::string body=f.readString().c_str();f.close();
 std::string hash,kind,packetBoot;uint64_t packetSeq=0;
 {DynamicJsonDocument env(4096),payload(3072);if(deserializeJson(env,body)||!sc::verifyJson(env.as<JsonVariantConst>(),telemetry,id,epoch,payload))return;hash=sc::sha256(sc::canonicalJson(payload.as<JsonVariantConst>()));kind=payload["kind"].as<std::string>();packetBoot=payload["boot_id"].as<std::string>();packetSeq=payload["seq"];}
 std::string response;if(request(kind=="command_receipt"?"/device/receipts":"/device/events",body,response)!=200)return;
 DynamicJsonDocument ack(2048);if(deserializeJson(ack,response))return;
 if(ack["committed"].as<bool>()&&ack["device_id"].as<std::string>()==id&&ack["key_epoch"].as<unsigned>()==epoch&&ack["boot_id"].as<std::string>()==packetBoot&&ack["seq"].as<uint64_t>()==packetSeq&&ack["payload_sha256"].as<std::string>()==hash)LittleFS.remove(path);
}
void poll(){
 std::string body;uint64_t pollSeq;
 {DynamicJsonDocument p(1536);identity(p,"poll");p["max_commands"]=1;p["board"]="nodemcuv2";p["ota_supported"]=false;pollSeq=sequence;body=sc::signJson(p.as<JsonVariantConst>(),telemetry,id,epoch);}
 std::string response;if(request("/device/poll",body,response)!=200)return;
 DynamicJsonDocument reply(8192),time(2048);if(deserializeJson(reply,response)||!sc::verifyJson(reply["signed_time"],commandKey,id,epoch,time))return;
 const uint64_t seconds=time["issued_at_s"];
 if(time["kind"]!="time"||time["request_boot_id"].as<std::string>()!=boot||time["request_seq"].as<uint64_t>()!=pollSeq||time["config_epoch"].as<unsigned>()!=configEpoch||seconds<clockFloor)return;
 DynamicJsonDocument state(512);state["command_seq"]=commandSequence;state["clock_floor"]=seconds;
 if(!atomic("/state.json",sc::canonicalJson(state.as<JsonVariantConst>()),true))return;
 measurementsAuthorized=time["measurements_authorized"].is<bool>()&&time["measurements_authorized"].as<bool>();authorizationAt=millis();
 clockFloor=seconds;anchor=seconds*1000;anchorMs=millis();trusted=true;timeval now{static_cast<time_t>(seconds),0};settimeofday(&now,nullptr);
 for(JsonVariantConst envelope:reply["commands"].as<JsonArrayConst>()){
  DynamicJsonDocument c(2048);if(!sc::verifyJson(envelope,commandKey,id,epoch,c)||c["kind"]!="relay_command")continue;
  const uint64_t seq=c["seq"],issued=c["issued_at_s"],expires=c["expires_at_s"];
  if(seq<=commandSequence||c["config_epoch"].as<unsigned>()!=configEpoch||c["policy_epoch"]!=time["policy_epoch"]||issued>seconds||expires<=seconds||expires<=issued||expires-issued>120)continue;
  const bool on=c["on"].as<bool>();const auto settings=cfg["prototype"];
  // Optional low-voltage pulse only; continuous/mains control and feedback are not qualified here.
  const bool permitted=!on||(settings["bench_output_enabled"].as<bool>()&&settings["bench_contacts_unused"].as<bool>()&&latest.calibrated&&static_cast<uint32_t>(millis()-measuredUptime)<1500&&currentLimit>0&&latest.amps<currentLimit&&reply["prepaid_policy"].isNull()&&reply["automation_policy"].isNull());
  DynamicJsonDocument receipt(2048);identity(receipt,"command_receipt");receipt["command_id"]=c["command_id"];receipt["command_seq"]=seq;receipt["result"]=permitted?"uncertain":"rejected";receipt["observed_on"]=nullptr;receipt["observed_at_ms"]=utcMs();receipt["reason_code"]=permitted?"bench_gpio_only_contact_unverified":"prototype_not_qualified";
  if(!enqueue(receipt)){relayOff();return;}
  state["command_seq"]=seq;state["clock_floor"]=clockFloor;if(!atomic("/state.json",sc::canonicalJson(state.as<JsonVariantConst>()),true)){relayOff();return;}commandSequence=seq;
  if(permitted&&on){digitalWrite(D1,activeLow?LOW:HIGH);outputOn=true;onStarted=millis();}else relayOff();
 }
}
bool declareChannels(){
 DynamicJsonDocument p(2048);identity(p,"config");auto manifest=p.createNestedObject("manifest");
 manifest["version"]=cfg["channel_manifest_version"]|1U;manifest["schema_version"]=1;
 const auto settings=cfg["prototype"];const std::string reference=settings["calibration_version"].as<std::string>();
 const bool calibrated=adcVerified&&settings["calibration_confirmed"].as<bool>()&&std::isfinite(gain)&&gain>0&&!reference.empty();
 manifest["calibration_version"]=calibrated?reference:"uncalibrated";
 auto channels=manifest.createNestedObject("channels");auto current=channels.createNestedObject("current_a");current["unit"]="A";current["has_calibration"]=calibrated;
 auto heartbeat=channels.createNestedObject("heartbeat");heartbeat["unit"]="timestamp";
 // GPIO output is not physical contact feedback. No voltage, watts or energy sensor is fitted.
 return enqueue(p);
}
void publish(){
 const bool reportMeasurement=manifestQueued&&latest.calibrated&&measurementsAuthorized&&static_cast<uint32_t>(millis()-authorizationAt)<60000&&static_cast<uint32_t>(millis()-measuredUptime)<1500;
 DynamicJsonDocument p(2048);identity(p,reportMeasurement?"telemetry":"heartbeat");p["role"]=profile;p["quality"]=latest.calibrated?"valid":"uncalibrated";
 auto metrics=p.createNestedObject("metrics");if(reportMeasurement)metrics["current_ma"]=static_cast<int64_t>(std::llround(latest.amps*1000));
 if(reportMeasurement){p["uptime_ms"]=measuredUptime;p["clock_quality"]=measuredTrusted?"trusted":"unknown";if(measuredTrusted)p["occurred_at_ms"]=measuredUtc;else p["occurred_at_ms"]=nullptr;}
 auto diagnostics=p.createNestedObject("diagnostics");diagnostics["adc_input_verified"]=adcVerified;diagnostics["calibrated"]=latest.calibrated;diagnostics["waveform_valid"]=latest.waveformValid;if(latest.complete)diagnostics["adc_rms_millicounts"]=static_cast<int64_t>(std::llround(latest.adcRms*1000));else diagnostics["adc_rms_millicounts"]=nullptr;diagnostics["contact_feedback"]=false;diagnostics["measurements_authorized"]=reportMeasurement;
 enqueue(p);
 Serial.printf("ADC RMS %.3f counts; calibrated=%s; ",latest.adcRms,latest.calibrated?"yes":"no");if(latest.calibrated)Serial.printf("current %.3f A\n",latest.amps);else Serial.println("current unavailable");
}
}
void setup(){
 Serial.begin(115200);digitalWrite(D1,HIGH);pinMode(D1,OUTPUT); // Given prototype starts inactive (active-low default).
 LittleFSConfig fs;fs.setAutoFormat(false);LittleFS.setConfig(fs);if(!LittleFS.begin())return;File f=LittleFS.open("/device.json","r");if(!f||deserializeJson(cfg,f)){f.close();return;}f.close();
 if(cfg["board"]!="nodemcuv2")return;id=cfg["device_id"].as<std::string>();origin=cfg["api_origin"].as<std::string>();ca=cfg["tls_ca_pem"].as<std::string>();profile=cfg["profile"].as<std::string>();epoch=cfg["key_epoch"];configEpoch=cfg["config_epoch"];
 if(id.size()!=36||origin.rfind("https://",0)!=0||ca.empty()||!epoch||!configEpoch||!sc::hexKey(cfg["telemetry_key_hex"],telemetry)||!sc::hexKey(cfg["command_key_hex"],commandKey)||telemetry==commandKey)return;
 auto settings=cfg["prototype"];activeLow=settings["relay_active_low"]|true;relayOff();adcVerified=settings["adc_input_verified"]|false;gain=settings["amperes_per_adc_rms"]|0.0;currentLimit=settings["current_limit_a"]|0.0;
 File saved=LittleFS.open("/state.json","r");if(saved){DynamicJsonDocument state(512);if(deserializeJson(state,saved)){saved.close();return;}commandSequence=state["command_seq"];clockFloor=state["clock_floor"];saved.close();}
 uint8_t random[16];os_get_random(random,sizeof(random));const char* hex="0123456789abcdef";for(auto b:random){boot+=hex[b>>4];boot+=hex[b&15];}
 const uint64_t hint=std::max<uint64_t>(clockFloor,cfg["bootstrap_unix_s"].as<uint64_t>());if(!hint)return;timeval now{static_cast<time_t>(hint),0};settimeofday(&now,nullptr);
 WiFi.mode(WIFI_STA);WiFi.begin(cfg["wifi_ssid"].as<const char*>(),cfg["wifi_password"].as<const char*>());ready=true;
}
void loop(){
 if(!ready){delay(10);return;}
 const uint32_t now=millis();unsigned pulse=cfg["prototype"]["bench_pulse_ms"]|250U;pulse=std::min(1000U,std::max(1U,pulse));if(outputOn&&static_cast<uint32_t>(now-onStarted)>=pulse)relayOff();
 const uint32_t at=micros();if(adcVerified&&static_cast<uint32_t>(at-lastSample)>=200){lastSample=at;auto window=sampler.sample(analogRead(A0),at,gain,cfg["prototype"]["calibration_confirmed"].as<bool>()&&!cfg["prototype"]["calibration_version"].as<std::string>().empty());if(window.complete){latest=window;measuredUptime=millis();measuredTrusted=trusted;measuredUtc=utcMs();if(!window.calibrated||currentLimit>0&&window.amps>=currentLimit)relayOff();}}
 if(!manifestQueued&&!outputOn)manifestQueued=declareChannels();
 if(!outputOn&&WiFi.status()==WL_CONNECTED&&static_cast<uint32_t>(now-lastNetwork)>=15000){lastNetwork=now;poll();if(!outputOn)flushOne();}
 if(!outputOn&&static_cast<uint32_t>(now-lastPublish)>=5000){lastPublish=now;publish();}
 delay(0);
}
#endif
