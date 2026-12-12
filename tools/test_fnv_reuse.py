"""Isolated host regression tests. Run from a VS developer shell on Windows."""
from pathlib import Path
root=Path(__file__).resolve().parents[1]
h=(root/'sdk/src/filesystem/devices/host_path_file.cpp').read_text()
s=(root/'sdk/src/filesystem/devices/stfs_container_file.cpp').read_text()
d=(root/'app/src/renut_engine/gpu/render/draw.cpp').read_text()
def part(s,a,b):return s[s.index(a):s.index(b,s.index(a))]
code="""
#include <algorithm>
#include <map>
#include <memory>
#include <mutex>
#include <tuple>
#include <vector>
#include <array>
#include <cassert>
#include <cstring>
#include <cstdint>
#include <cstdio>
#include <random>
using namespace std;
struct Meta {uint64_t largest_stored=100;};
map<int,Meta> g_range_files={{1,{}},{2,{}}};
uint64_t g_ranges_usage=0;
"""+part(h,'struct RangeEntry {','std::vector<RangeEntry> g_ranges;')+'std::vector<RangeEntry> g_ranges;\n'+part(h,'auto RangePosition(', '/*\n * Stores what the disk')+"""
using u32=uint32_t;
namespace d3d {constexpr u32 kMaxRenderTargets=4,kDeviceOffsetRenderTargets=0,kDeviceOffsetDepthStencil=16;}
struct GuestDevice {u32 va[5]={1,0,0,0,2};u32 U32(u32 o)const{return va[o/4];}};
struct ChainHint {uint64_t seq;u32 fields;};
constexpr u32 kFieldTargets=1;
struct Targets {};
uint64_t SurfaceEpochLocked(){return 8;}
u32 descriptors[3][4]={};
void SurfaceDescWords(u32 va,u32* out){memcpy(out,descriptors[va],16);}
"""+part(d,'struct TargetsReuse {','struct ViewportReuse')+part(d,'inline bool ChainTargetsMatch','// banjo-nx (2026-10-23, batch 6b')+"""
struct Win {void* entry=nullptr;size_t offset=0;vector<uint8_t>bytes;uint64_t last_used=0;};
struct Dev {array<Win,4>archive_windows_;uint64_t archive_window_clock_=0, archive_window_hits_=0,archive_window_hit_bytes_=0,archive_window_fills_=0;};
#define REXFS_INFO(...)
struct File{size_t size(){return 511;}} obj,*entry_=&obj;
size_t disk=0;
size_t ReadRuns(uint8_t* dst,size_t off,size_t n){disk+=n;for(size_t i=0;i<n;++i)dst[i]=uint8_t(off+i);return n;}
void archive(Dev* device,size_t byte_offset,size_t length){
 constexpr size_t kReadAhead=64;
 array<uint8_t,64> buffer{};
"""+part(s,'    auto& windows = device->archive_windows_', '    *out_bytes_read = done;')+"""
 assert(done==length);
 for(size_t i=0;i<length;i++)assert(buffer[i]==uint8_t(byte_offset+i));
}
"""+part(h,'static size_t FnvWindowPrefix','bool HostPathFile::FillWindow')+"""
struct FastPipeline {int pipeline=0;uint16_t stamp=0;};
FastPipeline g_fast_pipelines[4];
uint16_t g_fast_pipeline_stamp=65533;
unsigned g_fnv_pipeline_secondary=0;
bool four=true;
bool FnvFourWay(){return four;}
bool probe(unsigned fp_index,int key){
 auto same_inputs=[&](const FastPipeline& e){return e.pipeline==key;};
 auto answers=same_inputs;
 FastPipeline *cp=&g_fast_pipelines[fp_index];
 bool hit=answers(*cp);
 if(!hit){
"""+part(d,'      // Keep the 4096-entry budget','    if (hit) {')+"""
 if(!hit)c.pipeline=key;
 return hit;
}
void test_rc2(){
 for(int i=1;i<=4;i++)assert(!probe(0,i));
 for(int i=1;i<=4;i++)assert(probe(0,i));
 assert(g_fnv_pipeline_secondary==2);
 assert(!probe(0,5));assert(!probe(0,1));
 for(auto& p:g_fast_pipelines)p={};
 four=false;
 assert(!probe(0,1));assert(!probe(0,2));assert(!probe(0,3));assert(!probe(0,1));
 assert(FnvWindowPrefix(0,262144,196628,262144)==65516);
 assert(FnvWindowPrefix(200,30,201,8)==8);
 assert(FnvWindowPrefix(200,30,199,8)==0);
 assert(FnvWindowPrefix(200,30,230,8)==0);
 size_t fnv_archive_page_=32768;size_t file_size=100003;
 for(size_t byte_offset=0;byte_offset<110000;byte_offset+=17){
  for(size_t request:{4096u,6144u,16384u}){
"""+part(h,'    const size_t from = byte_offset % fnv_archive_page_;','      window_.resize(fnv_archive_page_);')+"""
    assert(page+from==byte_offset && page+length<=file_size);
    assert(from+request<=length);
    }else assert(byte_offset+request>file_size || from+request>fnv_archive_page_);
  }
 }
 puts("RC2 pipeline replacement, timestamp wrap, XMA overlap and archive bounds OK");
}
int main(){
 test_rc2();
 GuestDevice dev;g_targets_reuse.seq=7;g_targets_reuse.epoch=8;
 g_targets_reuse.va[0]=1;g_targets_reuse.va[4]=2;
 assert(ChainTargetsMatch(dev,{8,1}));assert(!ChainTargetsMatch(dev,{9,1}));
 descriptors[2][3]=1;assert(!ChainTargetsMatch(dev,{8,1}));descriptors[2][3]=0;
 dev.va[4]=0;assert(!ChainTargetsMatch(dev,{8,1}));dev.va[4]=2;
 g_targets_reuse.epoch=7;assert(!ChainTargetsMatch(dev,{8,1}));
 mt19937 gen(50);Dev dv; archive(&dv,0,64);archive(&dv,64,64);archive(&dv,32,64);assert(disk==128);
 for(int i=0;i<10000;i++){size_t start=gen()%511;archive(&dv,start,min(511-start,1+size_t(gen()%64)));}
 size_t hits=0,pairs=0;
 for(int z=0;z<5000;z++){
  g_ranges.clear();bool covered[256]={};
  for(unsigned id=1;id<=2;id++)for(int i=0;i<7;i++){
   size_t off=gen()%128;unsigned n=1+gen()%40;
   auto data=make_shared<vector<uint8_t>>();
   for(size_t j=off;j<off+n;j++){data->push_back(uint8_t(j+id));if(id==1)covered[j]=true;}
   g_ranges.insert(RangePosition(id,off,n),RangeEntry{id,off,n,data,0});
  }
  for(int i=0;i<20;i++){
   unsigned off=gen()%140,n=1+gen()%60,minimum=i%2?1+gen()%n:n;
   auto hit=SearchRange(1,off,n,true,true,minimum);
   if(!hit.data)continue;
   hits++;pairs+=bool(hit.tail);uint8_t buf[64]={};size_t len=hit.CopyTo(buf,n);
   assert(len>=minimum&&len<=n);
   for(unsigned j=0;j<len;j++)assert(covered[off+j]&&buf[j]==uint8_t(off+j+1));
  }
 }
 printf("100000 queries, %zu hits, %zu pairs; 10003 archive reads; target guards OK\\n",hits,pairs);
}
"""
if __name__ == '__main__':
    import subprocess
    import tempfile
    import sys
    with tempfile.TemporaryDirectory() as folder:
        tmp = Path(folder)
        (tmp/'check.cpp').write_text(code)
        if sys.platform == 'win32':
            subprocess.run(['cl','/nologo','/EHsc','/std:c++20','check.cpp'],cwd=tmp,check=True)
            exe = 'check.exe'
        else:
            subprocess.run(['c++','-std=c++20','check.cpp','-o','check'],cwd=tmp,check=True)
            exe = 'check'
        subprocess.run([str(tmp/exe)],cwd=tmp,check=True)
