// SIMULATOR ONLY: one short SDK session (RPC, ~1 s, CloseRPC), like state_probe.
#include "robot.h"
#include <cstdio>
#include <cstring>
#include <thread>
#include <chrono>
int main(int argc,char**argv){
  if(argc<2 || strcmp(argv[1],"192.168.58.2")==0){ fprintf(stderr,"refused: real robot\n"); return 2; }
  FRRobot r; int rc=r.RPC(argv[1]); if(rc){ printf("RPC rc=%d\n",rc); return 1; }
  std::this_thread::sleep_for(std::chrono::milliseconds(1000));
  int m=0,s=0; rc=r.GetRobotErrorCode(&m,&s);
  r.CloseRPC(); printf("ok rc=%d\n",rc); return 0;
}
