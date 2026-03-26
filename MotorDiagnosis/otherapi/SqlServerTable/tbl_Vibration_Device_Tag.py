import sys, os
sys.path.append(os.getcwd())
from SensorInformation import *

TagColumnNameList = "Table_ID,Device_Sys_ID,Active,TagName,Parameter_Name,Caption,RegGroup,StartReg,RegOffSet,Len,Real,DataType,ScaleFactor,Report,Unit,Description,TagSource,TagMapping,Threshold,ShowMap,SPC,USL,LSL,OutToPlc,Direction,Location,Limit_AB,Limit_BC,Limit_CD,Vibration_SPC,Vibration_SPC_Alarm,Vibration_Spectrum,Vibration_Spectrum_Alarm".split(sep=',')
ParameterNameList = ['1X_Amp', '1X_Phase', '2X_Amp', '2X_Phase', 'Direct', 'Gap', 'Not_1X_Amp', 'Smax', 'Time_Waveform', 'Auto_Spectrum', 'Feature_Spectrum']
VibrationNameList = ['1X Amp', '1X Phase', '2X Amp', '2X Phase', 'Direct', 'Gap', 'Not 1X Amp', 'Smax', 'TimeWave', 'Spectrum', 'Feature_Spectrum']

# get sensor information
SensorInformationDict = SensorInformationGet_DASHE()

DeviceTagList = []
counter = 1
for i in range(len(SensorInformationDict)):
    DeviceSysID = SensorInformationDict[i]['Device_Sys_ID']
    for j in range(len(SensorInformationDict[i]['LocalInformation'])):
        LocalName = SensorInformationDict[i]['LocalInformation'][j]['LocalName']
        for k in range(len(SensorInformationDict[i]['LocalInformation'][j]['DirectInformation'])):
            DirectName = SensorInformationDict[i]['LocalInformation'][j]['DirectInformation'][k]['DirectName']
            Tag = SensorInformationDict[i]['LocalInformation'][j]['DirectInformation'][k]['Tag']
            for VibrationName, ParameterName in zip(VibrationNameList, ParameterNameList):
                TempList = ['NULL'] * len(TagColumnNameList)
                TempList[TagColumnNameList.index('Table_ID')] = str(counter)
                TempList[TagColumnNameList.index('Device_Sys_ID')] = DeviceSysID
                TempList[TagColumnNameList.index('Active')] = '1'
                TempList[TagColumnNameList.index('TagName')] = Tag + '.' + LocalName + DirectName + '.' + VibrationName
                TempList[TagColumnNameList.index('Parameter_Name')] = ParameterName
                TempList[TagColumnNameList.index('Caption')] = LocalName + DirectName + '.' + ParameterName
                TempList[TagColumnNameList.index('Direction')] = DirectName
                TempList[TagColumnNameList.index('Location')] = LocalName
                if ParameterName in ['Time_Waveform', 'Auto_Spectrum', 'Feature_Spectrum']:
                    TempList[TagColumnNameList.index('DataType')] = 'Vector'
                else:
                    TempList[TagColumnNameList.index('DataType')] = 'Vector'
                TempList[TagColumnNameList.index('ScaleFactor')] = '1'
                TempList[TagColumnNameList.index('Report')] = '1'
                TempList[TagColumnNameList.index('Real')] = '1'
                TempList[TagColumnNameList.index('Limit_AB')] = '0'
                TempList[TagColumnNameList.index('Limit_BC')] = '0'
                TempList[TagColumnNameList.index('Limit_CD')] = '0'
                TempList[TagColumnNameList.index('Vibration_SPC')] = '0'
                TempList[TagColumnNameList.index('Vibration_SPC_Alarm')] = '0'
                TempList[TagColumnNameList.index('Vibration_Spectrum')] = '0'
                TempList[TagColumnNameList.index('Vibration_Spectrum_Alarm')] = '0'
                DeviceTagList.append(TempList)
                counter += 1

# save tbl_Vibration_Model_Tag
import pandas as pd
pd_data = pd.DataFrame(DeviceTagList, columns=TagColumnNameList)
pd_data.to_csv(r"C:\Users\970360\PycharmProjects\MotorPy\MotorDiagnosis\otherapi\SqlServerTable\tbl_Device_Tag.csv", index=False)