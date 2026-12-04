#include "current_sampler.hpp"
#include <cassert>
#include <iostream>
int main(){
 sc::CurrentSampler s;sc::CurrentWindow w;
 for(unsigned i=0;i<500;++i)w=s.sample(static_cast<unsigned>(512+100*std::sin(i*2*3.141592653589793/100)),i*200,.01,true);
 assert(w.complete&&w.waveformValid&&w.calibrated);assert(std::abs(w.adcRms-70.71)<1);assert(std::abs(w.amps-.7071)<.02);
 for(unsigned i=0;i<500;++i)w=s.sample(512,i*200,1,false);
 assert(w.waveformValid&&!w.calibrated&&w.adcRms==0); // Missing calibration is not 0 A.
 for(unsigned i=0;i<500;++i)w=s.sample(1023,i*200,.01,true);
 assert(!w.waveformValid&&!w.calibrated);
 for(unsigned i=0;i<500;++i)w=s.sample(512,i*3000,.01,true);
 assert(!w.waveformValid); // A network/sampling gap is not valid current.
 for(unsigned i=0;i<500;++i)w=s.sample(512,i*200,0,true);
 assert(!w.calibrated);
 std::cout<<"Actual ADC-window RMS, calibration absence, clipping and sample-gap checks passed.\n";
}
