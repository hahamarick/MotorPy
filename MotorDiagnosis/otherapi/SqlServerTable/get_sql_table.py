from SensorInformation import *
import pandas as pd


ParameterNameList = ['OA_Acc', 'OA_Vel', 'OA_Disp', 'Crest_Factor', 'Overall_Bearing', 'Time_Waveform', 'Auto_Spectrum', 'Feature_Spectrum']
VibrationNameList = ['Accel', 'Vel', 'Displ', 'Crest_factor', 'Bearing', 'time', 'Power_1', 'Feature_Spectrum']

## DASHI
DADHI_FLAG = False
if DADHI_FLAG:
    ParameterNameList = ['1X_Amp', '1X_Phase', '2X_Amp', '2X_Phase', 'Direct', 'Gap', 'Not_1X_Amp', 'Smax', 'Time_Wave', 'Spectrum']
    VibrationNameList = ParameterNameList

class getSQLTable(object):
    def __init__(self, SensorInformationDict):
        self.SensorInformationDict = SensorInformationDict

    def pd_save(self, FileName, DeviceTagList, TagColumnNameList):
        pd_data = pd.DataFrame(DeviceTagList, columns=TagColumnNameList)
        pd_data.to_csv(FileName, index=False)

    def getDevice_Tag(self):
        TagColumnNameList = "Table_ID, Device_Sys_ID, Active, TagName, Parameter_Name, Caption, RegGroup, StartReg, RegOffSet, Len, Real, DataType, ScaleFactor, Report, Unit, " \
                            "Description, TagSource, TagMapping, Threshold, ShowMap, SPC, USL, LSL, OutToPlc, Direction, Location, Limit_AB, Limit_BC, Limit_CD, Vibration_SPC, Vibration_Spectrum"\
                            .split(sep=', ')
        # TagColumnNameList = "Table_ID, Device_Sys_ID, Active, TagName, Parameter_Name, Caption, RegGroup, StartReg, RegOffSet, Len, Real, DataType, ScaleFactor, Report, Unit, " \
        #                     "Description, TagSource, TagMapping, Threshold, ShowMap, SPC, USL, LSL, OutToPlc, Direction, Location, Limit_AB, Limit_BC, Limit_CD, Vibration_SPC, Vibration_Spectrum".split(sep=', ')

        ## generator Device_Tag for table
        num_total = 0
        for i in range(len(self.SensorInformationDict)):
            for j in range(len(self.SensorInformationDict[i]['LocalInformation'])):
                num_total += len(self.SensorInformationDict[i]['LocalInformation'][j]['DirectInformation'])

        num_total = num_total * len(ParameterNameList)
        DeviceTagList = [['NULL'] * len(TagColumnNameList) for i in range(num_total)]

        counter = 0
        for i in range(len(self.SensorInformationDict)):
            DeviceSysID = self.SensorInformationDict[i]['Device_Sys_ID']
            for j in range(len(self.SensorInformationDict[i]['LocalInformation'])):
                LocalName = self.SensorInformationDict[i]['LocalInformation'][j]['LocalName']
                for k in range(len(self.SensorInformationDict[i]['LocalInformation'][j]['DirectInformation'])):
                    DirectName = self.SensorInformationDict[i]['LocalInformation'][j]['DirectInformation'][k]['DirectName']
                    Tag = self.SensorInformationDict[i]['LocalInformation'][j]['DirectInformation'][k]['Tag']
                    for VibrationName, ParameterName in zip(VibrationNameList, ParameterNameList):
                        TagName = Tag + '.' + VibrationName
                        CaptionName = LocalName + '.' + DirectName + '.' + ParameterName
                        DeviceTagList[counter][TagColumnNameList.index('Table_ID')] = str(counter + 1)
                        DeviceTagList[counter][TagColumnNameList.index('Device_Sys_ID')] = DeviceSysID
                        DeviceTagList[counter][TagColumnNameList.index('Active')] = '1'
                        DeviceTagList[counter][TagColumnNameList.index('TagName')] = TagName
                        DeviceTagList[counter][TagColumnNameList.index('Parameter_Name')] = ParameterName
                        DeviceTagList[counter][TagColumnNameList.index('Caption')] = CaptionName
                        DeviceTagList[counter][TagColumnNameList.index('Direction')] = DirectName
                        DeviceTagList[counter][TagColumnNameList.index('Location')] = LocalName
                        if ParameterName in ['Time_Waveform', 'Auto_Spectrum', 'Feature_Spectrum']:
                            DeviceTagList[counter][TagColumnNameList.index('DataType')] = 'Vector'
                        else:
                            DeviceTagList[counter][TagColumnNameList.index('DataType')] = 'Float'
                        DeviceTagList[counter][TagColumnNameList.index('ScaleFactor')] = '1'
                        DeviceTagList[counter][TagColumnNameList.index('Report')] = '1'
                        DeviceTagList[counter][TagColumnNameList.index('Real')] = '1'
                        if ParameterName in ['OA_Acc', 'OA_Vel', 'OA_Disp']:
                            DeviceTagList[counter][TagColumnNameList.index('Vibration_SPC')] = 'TRUE'
                            DeviceTagList[counter][TagColumnNameList.index('Limit_AB')] = 1 #SensorInformationDict[i]['LocalInformation'][j]['DirectInformation'][k]['AlarmValue'][ParameterName][0]
                            DeviceTagList[counter][TagColumnNameList.index('Limit_BC')] = 2 #SensorInformationDict[i]['LocalInformation'][j]['DirectInformation'][k]['AlarmValue'][ParameterName][1]
                            DeviceTagList[counter][TagColumnNameList.index('Limit_CD')] = 3 #SensorInformationDict[i]['LocalInformation'][j]['DirectInformation'][k]['AlarmValue'][ParameterName][2]
                        else:
                            DeviceTagList[counter][TagColumnNameList.index('Vibration_SPC')] = 'FALSE'
                        if ParameterName in ['Auto_Spectrum']:
                            DeviceTagList[counter][TagColumnNameList.index('Vibration_Spectrum')] = 'TRUE'
                        else:
                            DeviceTagList[counter][TagColumnNameList.index('Vibration_Spectrum')] = 'FALSE'

                        counter = counter + 1

        ## save Device_Tag
        self.pd_save("tbl_Device_Tag.csv", DeviceTagList, TagColumnNameList)

    def getDevice(self):
        TagColumnName = ["Sys_ID", "Active", "DeviceName", "Caption", "Location", "Longitude", "Latitude", "Real", "Com", "Station_ID", "Status", "Description", "OEE", "OEE_Output_Tag",
                         "Output_Target", "OEE_QUA_Tag", "OEE_QUA_Target", "OEE_QUA_df", "OEE_Status_Tag", "OEE_Status_Threshold", "SeriesNumber", "RPM", "Power", "HP", "RatedVoltage", "GraphID",
                         "AlarmLevel", "Vibration_MSPC_ID"]

        # generator Vibration_Model_Tag table
        num_total = len(self.SensorInformationDict)
        DeviceList = [['NULL'] * len(TagColumnName) for i in range(num_total)]

        counter = 0
        for i in range(len(self.SensorInformationDict)):
            DeviceList[counter][TagColumnName.index('Sys_ID')] = self.SensorInformationDict[i]['Device_Sys_ID']
            DeviceList[counter][TagColumnName.index('Active')] = '1'
            DeviceList[counter][TagColumnName.index('DeviceName')] = 'Machine'
            DeviceList[counter][TagColumnName.index('Caption')] = self.SensorInformationDict[i]['AreaName'] + '_' + self.SensorInformationDict[i]['MachineName']
            DeviceList[counter][TagColumnName.index('Real')] = '1'
            DeviceList[counter][TagColumnName.index('Status')] = '1'
            DeviceList[counter][TagColumnName.index('Vibration_MSPC_ID')] = self.SensorInformationDict[i]['Device_Sys_ID']
            counter += 1

        # save tbl_Vibration_Model_Tag
        pd_data = pd.DataFrame(DeviceList, columns=TagColumnName)
        pd_data.to_csv("tbl_Device.csv", index=False, encoding='utf-8')


    def getVibrationModelTag(self):
        TagColumnName = ['Table_ID', 'Model_ID', 'Active', 'TagName', 'Parameter_Name', 'Caption', 'DataType', 'CalType', 'Unit', 'Description']

        ParameterNameList = ['T2_value', 'T2_limit', 'SPE', 'SPE_limit', 'Falult_Value', 'Falult_Classification', 'T2_Contribution', 'SPE_Contribution', 'MSPC_Status',
                             'T2_Normal', 'SPE_Normal', 'ResidualStatus', 'ResidualValue', 'ResidualLimit', 'ModelTypeID', 'Predictive', 'RealYValue', 'ModelID',
                             'T2_AlarmPoint', 'SPE_AlarmPoint', 'Vrms_Status']

        ## generator Vibration_Model_Tag table
        num_total = len(self.SensorInformationDict) * len(ParameterNameList)
        VibrationModelTagList = [['NULL'] * len(TagColumnName) for i in range(num_total)]

        counter = 0
        for i in range(len(self.SensorInformationDict)):
            for j in range(len(ParameterNameList)):
                VibrationModelTagList[counter][TagColumnName.index('Table_ID')] = str(counter + 1)
                VibrationModelTagList[counter][TagColumnName.index('Model_ID')] = self.SensorInformationDict[i]['Device_Sys_ID']
                VibrationModelTagList[counter][TagColumnName.index('Active')] = '1'
                VibrationModelTagList[counter][TagColumnName.index('TagName')] = self.SensorInformationDict[i]['Device_Sys_ID'] + '.' + ParameterNameList[j]
                VibrationModelTagList[counter][TagColumnName.index('Parameter_Name')] = ParameterNameList[j]
                VibrationModelTagList[counter][TagColumnName.index('Caption')] = ParameterNameList[j]
                if ParameterNameList[j] in ['T2_limit', 'SPE_limit', 'T2_Contribution', 'SPE_Contribution', 'ResidualStatus', 'ResidualValue', 'ResidualLimit', 'Predictive	RealYValue']:
                    VibrationModelTagList[counter][TagColumnName.index('DataType')] = 'Vector'
                else:
                    VibrationModelTagList[counter][TagColumnName.index('DataType')] = 'Float'
                VibrationModelTagList[counter][TagColumnName.index('CalType')] = 'MSPC'
                counter += 1

        # save tbl_Vibration_Model_Tag
        pd_data = pd.DataFrame(VibrationModelTagList, columns=TagColumnName)
        pd_data.to_csv("tbl_Vibration_Model_Tag.csv", index=False)


    def getVibrationSPCTag(self):
        TagColumnName = ["Device_Sys_ID", "Location", "Direction", "Parameter_Name", "TagName"]
        # ParameterNameList = ['OA_Acc', 'OA_Vel', 'OA_Disp', 'Crest_Factor', 'Overall_Bearing', 'Auto_Spectrum']

        ## generator Vibration_Model_Tag table
        num_total = 0
        RemoveTag = 'Auto_Spectrum'
        for i in range(len(self.SensorInformationDict)):
            # add Location.ALL.Status numbers
            if RemoveTag in ParameterNameList:  # 'Auto_Spectrum' in ParameterNameList:
                num_total += len(self.SensorInformationDict[i]['LocalInformation']) * (len(ParameterNameList) - 1)
            else:
                num_total += len(self.SensorInformationDict[i]['LocalInformation']) * len(ParameterNameList)

            for j in range(len(self.SensorInformationDict[i]['LocalInformation'])):
                num_total += len(self.SensorInformationDict[i]['LocalInformation'][j]['DirectInformation']) * len(ParameterNameList)

        DeviceTagList = [['NULL'] * len(TagColumnName) for i in range(num_total)]

        counter = 0
        for i in range(len(self.SensorInformationDict)):
            DeviceSysID = self.SensorInformationDict[i]['Device_Sys_ID']
            for j in range(len(self.SensorInformationDict[i]['LocalInformation'])):
                LocalName = self.SensorInformationDict[i]['LocalInformation'][j]['LocalName']
                for k in range(len(self.SensorInformationDict[i]['LocalInformation'][j]['DirectInformation'])):
                    DirectName = self.SensorInformationDict[i]['LocalInformation'][j]['DirectInformation'][k]['DirectName']
                    for l in range(len(ParameterNameList)):
                        ParameterName = ParameterNameList[l]
                        TagName = DeviceSysID + '.' + LocalName + '.' + DirectName + '.' + ParameterName + '.' + 'Status'
                        DeviceTagList[counter][TagColumnName.index('Device_Sys_ID')] = DeviceSysID
                        DeviceTagList[counter][TagColumnName.index('Location')] = LocalName
                        DeviceTagList[counter][TagColumnName.index('Direction')] = DirectName
                        DeviceTagList[counter][TagColumnName.index('Parameter_Name')] = ParameterName
                        DeviceTagList[counter][TagColumnName.index('TagName')] = TagName
                        counter += 1

        if RemoveTag in ParameterNameList:
            ParameterNameList.remove(RemoveTag)
        for i in range(len(self.SensorInformationDict)):
            DeviceSysID = self.SensorInformationDict[i]['Device_Sys_ID']
            for j in range(len(self.SensorInformationDict[i]['LocalInformation'])):
                LocalName = self.SensorInformationDict[i]['LocalInformation'][j]['LocalName']
                DirectName = 'ALL'
                for l in range(len(ParameterNameList)):
                    ParameterName = ParameterNameList[l]
                    TagName = DeviceSysID + '.' + LocalName + '.' + DirectName + '.' + ParameterName + '.' + 'Status'
                    DeviceTagList[counter][TagColumnName.index('Device_Sys_ID')] = DeviceSysID
                    DeviceTagList[counter][TagColumnName.index('Location')] = LocalName
                    DeviceTagList[counter][TagColumnName.index('Direction')] = DirectName
                    DeviceTagList[counter][TagColumnName.index('Parameter_Name')] = ParameterName
                    DeviceTagList[counter][TagColumnName.index('TagName')] = TagName
                    counter += 1

        ## save Device_Tag
        pd_data = pd.DataFrame(DeviceTagList, columns=TagColumnName)
        pd_data.to_csv("tbl_Vibration_SPC_Tag.csv", index=False)


if __name__ == '__main__':
    SensorInformationDict = SensorInformationGet_TOUFEN()
    get_table = getSQLTable(SensorInformationDict)
    get_table.getDevice_Tag()
    get_table.getDevice()
    get_table.getVibrationModelTag()
    get_table.getVibrationSPCTag()
