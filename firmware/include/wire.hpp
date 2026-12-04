#pragma once
#include <string>
#include <array>
#include <cstdint>
#include <vector>
#include <algorithm>
#include "crypto.hpp"
#include <ArduinoJson.h>
#include <cstring>
#if defined(ARDUINO_ARCH_ESP8266)
#include <bearssl/bearssl.h>
#elif defined(ARDUINO)
#include <mbedtls/sha256.h>
#include <mbedtls/pk.h>
#else
#include <openssl/evp.h>
#include <openssl/pem.h>
#include <openssl/sha.h>
#endif
namespace sc {
inline std::string sha256(const std::string& s){
 unsigned char digest[32];
#if defined(ARDUINO_ARCH_ESP8266)
 br_sha256_context ctx;br_sha256_init(&ctx);br_sha256_update(&ctx,s.data(),s.size());br_sha256_out(&ctx,digest);
#elif defined(ARDUINO)
 if(mbedtls_sha256_ret(reinterpret_cast<const unsigned char*>(s.data()),s.size(),digest,0)!=0)return {};
#else
 if(!SHA256(reinterpret_cast<const unsigned char*>(s.data()),s.size(),digest))return {};
#endif
 static const char hex[]="0123456789abcdef";std::string out;for(auto b:digest){out+=hex[b>>4];out+=hex[b&15];}return out;
}
inline bool hexKey(const char* s,std::array<uint8_t,32>& key){
 if(!s||strlen(s)!=64)return false;
 auto digit=[](char c)->int{return c>='0'&&c<='9'?c-'0':c>='a'&&c<='f'?c-'a'+10:-1;};
 for(unsigned i=0;i<32;++i){int a=digit(s[2*i]),b=digit(s[2*i+1]);if(a<0||b<0)return false;key[i]=static_cast<uint8_t>((a<<4)|b);}return true;
}
inline bool decode64(const std::string& encoded,std::string& out,bool url=true){
 const std::string alphabet=url?"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_":"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
 uint32_t bits=0;unsigned held=0;out.clear();bool pad=false;
 for(char c:encoded){if(c=='='&&!url){pad=true;continue;}if(pad)return false;auto index=alphabet.find(c);if(index==std::string::npos)return false;bits=(bits<<6)|static_cast<uint32_t>(index);held+=6;if(held>=8){held-=8;out+=static_cast<char>((bits>>held)&255);}}
 return held<6 && (held==0 || (bits&((1u<<held)-1))==0);
}
// Canonical SC1 bytes match Python ensure_ascii=True; invalid strings/floats fail closed.
inline std::string canonicalString(const std::string& value){
 std::string out="\"";const char* digits="0123456789abcdef";
 auto unicode=[&](uint32_t cp){out+="\\u";for(int shift=12;shift>=0;shift-=4)out+=digits[(cp>>shift)&15];};
 for(size_t i=0;i<value.size();){
  const auto first=static_cast<unsigned char>(value[i++]);uint32_t cp=first;
  if(first>=128){unsigned remaining=0;uint32_t minimum=0;
   if(first>=0xc2&&first<=0xdf){remaining=1;cp=first&31;minimum=0x80;}
   else if(first>=0xe0&&first<=0xef){remaining=2;cp=first&15;minimum=0x800;}
   else if(first>=0xf0&&first<=0xf4){remaining=3;cp=first&7;minimum=0x10000;}
   else return {};
   if(i+remaining>value.size())return {};
   while(remaining--){const auto next=static_cast<unsigned char>(value[i++]);if((next&0xc0)!=0x80)return {};cp=(cp<<6)|(next&63);}
   if(cp<minimum||cp>0x10ffff||(cp>=0xd800&&cp<=0xdfff))return {};
  }
  if(cp=='"')out+="\\\"";else if(cp=='\\')out+="\\\\";
  else if(cp=='\b')out+="\\b";else if(cp=='\f')out+="\\f";else if(cp=='\n')out+="\\n";else if(cp=='\r')out+="\\r";else if(cp=='\t')out+="\\t";
  else if(cp<32||cp>=127){if(cp<=0xffff)unicode(cp);else{cp-=0x10000;unicode(0xd800+(cp>>10));unicode(0xdc00+(cp&1023));}}
  else out+=static_cast<char>(cp);
 }
 return out+'"';
}
inline std::string canonicalJson(JsonVariantConst v){
 if(v.is<JsonObjectConst>()){
  std::vector<std::string> keys;for(JsonPairConst pair:v.as<JsonObjectConst>()){const auto key=pair.key();if(std::strlen(key.c_str())!=key.size())return {};keys.emplace_back(key.c_str(),key.size());}std::sort(keys.begin(),keys.end());
  std::string out="{";for(const auto& key:keys){const auto name=canonicalString(key),value=canonicalJson(v[key]);if(name.empty()||value.empty())return {};if(out.size()>1)out+=',';out+=name+':'+value;}return out+"}";
 }
 if(v.is<JsonArrayConst>()){std::string out="[";for(JsonVariantConst item:v.as<JsonArrayConst>()){const auto value=canonicalJson(item);if(value.empty())return {};if(out.size()>1)out+=',';out+=value;}return out+"]";}
 if(v.isNull())return "null";
 if(v.is<bool>())return v.as<bool>()?"true":"false";
 if(v.is<int64_t>())return std::to_string(v.as<int64_t>());
 if(v.is<uint64_t>())return std::to_string(v.as<uint64_t>());
 if(v.is<const char*>()){const auto value=v.as<JsonString>();return canonicalString(std::string(value.c_str(),value.size()));}
 return {}; // Signed floating-point values are forbidden by SC1.
}
inline std::string signJson(JsonVariantConst payload,const std::array<uint8_t,32>& key,const std::string& device,unsigned epoch){
 if(!epoch||!payload.is<JsonObjectConst>()||payload["device_id"].as<std::string>()!=device||!payload["key_epoch"].is<unsigned>()||payload["key_epoch"].as<unsigned>()!=epoch)return {};
 const auto bytes=canonicalJson(payload);if(bytes.empty()||bytes.size()>8192)return {};
 const auto encoded=base64url(bytes);const auto signature=envelopeSignature(key,device,epoch,encoded);
 DynamicJsonDocument doc(16000);doc["device_id"]=device;doc["key_epoch"]=epoch;doc["payload_b64"]=encoded;doc["signature"]=signature;std::string out;serializeJson(doc,out);return out;
}
inline bool verifyJson(JsonVariantConst envelope,const std::array<uint8_t,32>& key,const std::string& device,unsigned epoch,JsonDocument& payload){
 if(!envelope.is<JsonObjectConst>()||envelope.size()!=4||!epoch||!envelope["key_epoch"].is<unsigned>()||envelope["device_id"].as<std::string>()!=device||envelope["key_epoch"].as<unsigned>()!=epoch)return false;
 const auto encoded=envelope["payload_b64"].as<std::string>();if(encoded.size()>10924)return false;
 if(!equalSignature(envelopeSignature(key,device,epoch,encoded),envelope["signature"].as<std::string>()))return false;
 std::string bytes;if(!decode64(encoded,bytes)||bytes.size()>8192||deserializeJson(payload,bytes)||canonicalJson(payload.as<JsonVariantConst>())!=bytes)return false;
 return payload["device_id"].as<std::string>()==device&&payload["key_epoch"].as<unsigned>()==epoch;
}
inline bool verifyManifest(JsonVariantConst manifest,const std::string& signature,const std::string& publicPem){
 std::string decoded;if(!decode64(signature,decoded,false))return false;
#if defined(ARDUINO_ARCH_ESP8266)
 (void)manifest;(void)signature;(void)publicPem;return false; // Prototype OTA is unsupported, never insecurely accepted.
#elif !defined(ARDUINO)
 BIO* bio=BIO_new_mem_buf(publicPem.data(),static_cast<int>(publicPem.size()));if(!bio)return false;
 EVP_PKEY* key=PEM_read_bio_PUBKEY(bio,nullptr,nullptr,nullptr);BIO_free(bio);if(!key)return false;
 EVP_MD_CTX* context=EVP_MD_CTX_new();const auto bytes=canonicalJson(manifest);
 bool ok=context&&EVP_PKEY_base_id(key)==EVP_PKEY_RSA&&EVP_PKEY_bits(key)>=3072&&EVP_DigestVerifyInit(context,nullptr,EVP_sha256(),nullptr,key)==1&&EVP_DigestVerify(context,reinterpret_cast<const unsigned char*>(decoded.data()),decoded.size(),reinterpret_cast<const unsigned char*>(bytes.data()),bytes.size())==1;
 EVP_MD_CTX_free(context);EVP_PKEY_free(key);return ok;
#else
 mbedtls_pk_context key;mbedtls_pk_init(&key);
 int result=mbedtls_pk_parse_public_key(&key,reinterpret_cast<const unsigned char*>(publicPem.c_str()),publicPem.size()+1);
 const auto bytes=canonicalJson(manifest);unsigned char digest[32];
 if(!result)result=mbedtls_sha256_ret(reinterpret_cast<const unsigned char*>(bytes.data()),bytes.size(),digest,0);
 if(!result && (mbedtls_pk_get_bitlen(&key)<3072 || !mbedtls_pk_can_do(&key,MBEDTLS_PK_RSA)))result=-1;
 if(!result)result=mbedtls_pk_verify(&key,MBEDTLS_MD_SHA256,digest,32,reinterpret_cast<const unsigned char*>(decoded.data()),decoded.size());
 mbedtls_pk_free(&key);return result==0;
#endif
}
}
