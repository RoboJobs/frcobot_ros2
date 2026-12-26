# C++ SDK 2.3.4 requests vs Python SDK 2.2.1 (static)

Summary: {'NOT-IN-PY': 18, 'match': 115, 'DIFF': 1}

| method | verdict | C++ sent | Python sends |
|---|---|---|---|
| <unparsed: not well-formed (invalid token): line 3, column 50> | NOT-IN-PY | parse-error:not well-formed (invalid token): line 3, column 50 |  |
| GetDIConfig | NOT-IN-PY |  |  |
| GetDIConfigLevel | NOT-IN-PY |  |  |
| GetDOConfig | NOT-IN-PY |  |  |
| GetDOConfigLevel | NOT-IN-PY |  |  |
| GetStandardDILevel | NOT-IN-PY |  |  |
| GetStandardDOLevel | NOT-IN-PY |  |  |
| GetToolDIConfig | NOT-IN-PY |  |  |
| GetToolDIConfigLevel | NOT-IN-PY |  |  |
| SetDIConfig | NOT-IN-PY | A[8:i] |  |
| SetDIConfigLevel | NOT-IN-PY | A[8:i] |  |
| SetDOConfig | NOT-IN-PY | A[8:i] |  |
| SetDOConfigLevel | NOT-IN-PY | A[8:i] |  |
| SetExAxisCmdDoneTime | NOT-IN-PY | A[1:d] |  |
| SetStandardDILevel | NOT-IN-PY | A[8:i] |  |
| SetStandardDOLevel | NOT-IN-PY | A[8:i] |  |
| SetToolDIConfig | NOT-IN-PY | A[2:i] |  |
| SetToolDIConfigLevel | NOT-IN-PY | A[2:i] |  |
| SetWeldMachineCtrlMode | DIFF | i i | i |
| ActGripper | match | i i | i i |
| ArcWeldTraceAIChannelCurrent | match | i | i |
| ArcWeldTraceAIChannelVoltage | match | i | i |
| ArcWeldTraceCurrentPara | match | d d d d | d d d d |
| ArcWeldTraceVoltagePara | match | d d d d | d d d d |
| AuxServoClearError | match | i | i |
| AuxServoEnable | match | i i | i i |
| AuxServoGetAcc | match |  |  |
| AuxServoGetEmergencyStopAcc | match |  |  |
| AuxServoGetParam | match | i | i |
| AuxServoSetAcc | match | d d | d d |
| AuxServoSetControlMode | match | i i | i i |
| AuxServoSetEmergencyStopAcc | match | d d | d d |
| AuxServoSetParam | match | i i i i i d | i i i i i d |
| AuxServoSetStatusID | match | i | i |
| ComputeTcp4 | match |  |  |
| ComputeTool | match |  |  |
| ComputeToolCoordWithPoints | match | i A[6:d] A[6:d] A[6:d] A[6:d] A[6:d] A[6:d] | i ? ? ? ? ? ? |
| ComputeWObjCoordWithPoints | match | i A[6:d] A[6:d] A[6:d] i | i ? ? ? i |
| DragTeachSwitch | match | i | i |
| ExtAxisActiveECoordSys | match | i i d d d d d d i | i i ? ? ? ? ? ? i |
| ExtAxisComputeECoordSys | match |  |  |
| ExtAxisGetCoord | match |  |  |
| ExtAxisServoOn | match | i i | i i |
| ExtAxisSetHoming | match | i i d d | i i d d |
| ExtAxisSetRefPoint | match | i | i |
| ExtDevGetUDPComParam | match |  |  |
| ExtDevLoadUDPDriver | match |  |  |
| ExtDevSetUDPComParam | match | s i i i i i i i i i | s i i i i i i i i i |
| ExtDevUDPClientComClose | match |  |  |
| ExtDevUDPClientComReset | match |  |  |
| FileDelete | match | i s | ? ? |
| FrictionCompensationOnOff | match | i | i |
| GetCtrlOpenLUAName | match |  |  |
| GetDHCompensation | match |  |  |
| GetExDevProtocol | match |  |  |
| GetForwardKin | match | A[6:d] | A[d] |
| GetInverseKin | match | i A[6:d] i | i A[d] i |
| GetLuaList | match |  |  |
| GetSoftwareVersion | match |  |  |
| GetTCPOffset | match | i | i |
| GetTrajectoryStartPose | match | s | s |
| ImmStopJOG | match |  |  |
| Mode | match | i | i |
| MoveC | match | A | A<br>A[6:?] A[d] A[4:d] A[d] i A[d] A[6:?] A[d] A[4:d] A[d] i A[d] d d |
| MoveGripper | match | i i i i i i i d i i | i i i i i i i d i i |
| MoveJ | match | A[6:d] A[6:d] i i d d d A[4:d] d i A[6:d] | A[d] A[6:?] i i d d d A[d] d i A[d]<br>A[d] A[d] i i d d d A[d] d i A[d] |
| MoveL | match | A | A<br>A[6:?] A[6:?] i i d d d d i A[d] i i A<br>A[d] A[d] i i d d d d i A[d] i i A |
| PointsOffsetDisable | match |  |  |
| PointsOffsetEnable | match | i A[6:d] | i A[d] |
| ProgramLoad | match | s | s |
| ProgramPause | match |  |  |
| ProgramResume | match |  |  |
| ProgramStop | match |  |  |
| ResetAllError | match |  |  |
| RobotEnable | match | i | i |
| ServoJ | match | A[6:d] A[4:d] d d d d d i | A[d] A[d] d d d d d i |
| SetAO | match | i d i | i d i |
| SetAirControlExtDoNum | match | i | i |
| SetAnticollision | match | i A[6:d] i | i A[d] i |
| SetArcDoneExtDiNum | match | i | i |
| SetArcStartExtDoNum | match | i | i |
| SetAspirated | match | i i | i i |
| SetAuxAO | match | i d i | i d ? |
| SetAuxDO | match | i i i i | i ? ? ? |
| SetAxisDHParaConfig | match | i d d d d d d d d | i d d d d d d d d |
| SetCollisionStrategy | match | i i i i A[6:i] | i i i i A[i] |
| SetCtrlOpenLUAName | match | i s | i s |
| SetDO | match | i i i i | i i i i |
| SetExDevProtocol | match | i | i |
| SetExToolCoord | match | i A[6:d] A[6:d] | i A[d] A[d] |
| SetExToolList | match | i A[6:d] A[6:d] | i A[d] A[d] |
| SetExtDIWeldBreakOffRecover | match | i i | i i |
| SetForwardWireFeed | match | i i | i i |
| SetFrictionValue_ceiling | match | A[6:d] | A[d] |
| SetFrictionValue_freedom | match | A[6:d] | A[d] |
| SetFrictionValue_level | match | A[6:d] | A[d] |
| SetFrictionValue_wall | match | A[6:d] | A[d] |
| SetLoadCoord | match | d d d i | d d d i |
| SetLoadWeight | match | i d | i d |
| SetReverseWireFeed | match | i i | i i |
| SetRobotInstallAngle | match | d d | d d |
| SetRobotInstallPos | match | i | i |
| SetRobotPosToAxis | match | i | i |
| SetSpeed | match | i | i |
| SetTcp4RefPoint | match | i | i |
| SetToolAO | match | i d i | i d i |
| SetToolCoord | match | i A[6:d] i i i i | i A[d] i i i i |
| SetToolDO | match | i i i i | i i i i |
| SetToolList | match | i A[6:d] i i i | i A[d] i i i |
| SetToolPoint | match | i | i |
| SetTrajectoryJSpeed | match | d | d |
| SetWObjCoord | match | i A[6:d] i | i A[d] i |
| SetWObjList | match | i A[6:d] i | i A[d] i |
| SetWeldReadyExtDiNum | match | i | i |
| SetWireForwardFeedExtDoNum | match | i | i |
| SetWireReverseFeedExtDoNum | match | i | i |
| SetWireSearchExtDIONum | match | i i | i i |
| SplineEnd | match |  |  |
| SplinePTP | match | A[6:d] A[6:d] i i d d d | A[d] A[6:?] i i d d d |
| SplineStart | match |  |  |
| StartJOG | match | i i i d d d | i i i d d d |
| StopJOG | match | i | i |
| TractorEnable | match | i | i |
| UnloadCtrlOpenLUA | match | i | i |
| WeldingGetCheckArcInterruptionParam | match |  |  |
| WeldingGetCurrentRelation | match |  |  |
| WeldingGetReWeldAfterBreakOffParam | match |  |  |
| WeldingGetVoltageRelation | match |  |  |
| WeldingSetCheckArcInterruptionParam | match | i i | i i |
| WeldingSetCurrent | match | i d i i | i d i i |
| WeldingSetCurrentRelation | match | d d d d i | d d d d i |
| WeldingSetReWeldAfterBreakOffParam | match | i d d i | i d d i |
| WeldingSetVoltage | match | i d i i | i d i i |
| WeldingSetVoltageRelation | match | d d d d i | d d d d i |
