#pragma once
#include <cmath>
#include <algorithm>
#include <cstdint>
namespace sc {
// One real ADC sample per call. No assumed mains voltage, watts, energy or amperage gain.
struct CurrentWindow { bool complete=false, waveformValid=false, calibrated=false; double adcMean=0,adcRms=0,amps=0; unsigned samples=0; };
class CurrentSampler {
 unsigned count_=0,maxAdc_;double mean_=0,m2_=0;uint32_t first_=0,last_=0;bool clipped_=false,gap_=false;
 public:
 explicit CurrentSampler(unsigned maximum=1023):maxAdc_(maximum){}
 void reset(){count_=0;mean_=m2_=0;first_=last_=0;clipped_=gap_=false;}
 CurrentWindow sample(unsigned raw,uint32_t microsNow,double ampsPerCount,bool calibrated){
  if(!count_)first_=microsNow;
  else if(static_cast<uint32_t>(microsNow-last_)>2000)gap_=true;
  last_=microsNow;clipped_=clipped_||raw==0||raw>=maxAdc_;
  ++count_;const double delta=raw-mean_;mean_+=delta/count_;m2_+=delta*(raw-mean_);
  if(count_<500)return {};
  CurrentWindow result;result.complete=true;result.samples=count_;result.adcMean=mean_;result.adcRms=std::sqrt(std::max(0.0,m2_/count_));
  const auto elapsed=static_cast<uint32_t>(microsNow-first_);
  result.waveformValid=!clipped_&&!gap_&&elapsed>=90000&&elapsed<=200000&&std::isfinite(result.adcRms);
  result.calibrated=result.waveformValid&&calibrated&&std::isfinite(ampsPerCount)&&ampsPerCount>0;
  if(result.calibrated)result.amps=result.adcRms*ampsPerCount;
  reset();return result;
 }
};
}
