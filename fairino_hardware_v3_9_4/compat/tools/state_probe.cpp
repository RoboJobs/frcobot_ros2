// Read-only state probe: connects via SDK, prints fault/estop/mode fields, disconnects.
#include "robot.h"
#include <cstdio>
#include <cstdlib>
#include <thread>
#include <chrono>
int main(int argc,char**argv){
  const char* ip = argc>1?argv[1]:"192.168.50.2";
  FRRobot r; int rc=r.RPC(ip); printf("RPC rc=%d\n",rc); if(rc) return 1;
  std::this_thread::sleep_for(std::chrono::milliseconds(800));
  ROBOT_STATE_PKG s{}; rc=r.GetRobotRealTimeState(&s);
  printf("state rc=%d prog=%u robot_state=%u main=%d sub=%d mode=%u estop=%u safety_si0=%u si1=%u collision=%u enable=%d motion_done=%d mcq=%d\n",
    rc,s.program_state,s.robot_state,s.main_code,s.sub_code,s.robot_mode,s.EmergencyStop,s.safety_stop0_state,s.safety_stop1_state,s.collisionState,s.rbtEnableState,s.motion_done,s.mc_queue_len);
  printf("joints:"); for(double j:s.jt_cur_pos) printf(" %.3f",j); printf("\n");
  int m=0,sub=0; rc=r.GetRobotErrorCode(&m,&sub); printf("GetRobotErrorCode rc=%d main=%d sub=%d\n",rc,m,sub);
  r.CloseRPC(); return 0;
}
