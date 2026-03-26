import pandas as pd

def searchTagName(dfsDict, DivisionID, MeterLoop, S_Parameter_Name):
    if MeterLoop == 'P11_PM710' and S_Parameter_Name == 'MMXU1\A\phsA':
        print(MeterLoop, S_Parameter_Name)
        print(MeterLoop + '\\' + S_Parameter_Name)

    TagName = ''
    TagList = dfsDict['TagName'][dfsDict['TagName']['DivisionID']==DivisionID]['TagName'].values.tolist()
    TagList = [s for s in TagList if MeterLoop in s]
    TagList = [s for s in TagList if S_Parameter_Name in s]
    retList = []
    for i, tagname in enumerate(TagList):
        CheckList = tagname.split('\\')[0].split('.')[-1]
        if CheckList == MeterLoop:
            retList.append(tagname)
    TagList = retList

    retList = []
    if len(TagList) > 1:
        for i, tagname in enumerate(TagList):
            CheckList = S_Parameter_Name.split('\\')
            ret = True
            for checkstr in CheckList:
                ret = ret and checkstr in tagname.split('\\')
            if ret:
                retList.append(tagname)
        TagList = retList

    if len(TagList) == 1:
        TagName = TagList[0]

    return TagName

def get_tbl_Device_Tag(dfsDict):
    idx = 1
    for i in range(dfsDict['tbl_Device'].shape[0]):
        for j in range(dfsDict['Parameter_Name'].shape[0]):
            print("idx = %d"%(idx))
            if not isinstance(dfsDict['Parameter_Name'].loc[j]['S_Parameter_Name'], str):
                continue
            ## initiall tbl_Device_Tag row data
            dfsDict['tbl_Device_Tag'].loc[idx] = ['NULL'] * len(dfsDict['tbl_Device_Tag'].columns.values)
            ## Table_ID
            dfsDict['tbl_Device_Tag'].loc[idx]['Table_ID'] = idx
            ## Device_Sys_ID
            dfsDict['tbl_Device_Tag'].loc[idx]['Device_Sys_ID'] = dfsDict['tbl_Device'].loc[i]['Sys_ID']
            ## Active
            dfsDict['tbl_Device_Tag'].loc[idx]['Active'] = dfsDict['tbl_Device'].loc[i]['Active']
            ## TagName
            if dfsDict['Parameter_Name']['VirtualTag'][j] != 1:
                DivisionID = dfsDict['tbl_DivisionDeviceMapping'].loc[dfsDict['tbl_DivisionDeviceMapping']['DeviceID']==dfsDict['tbl_Device'].loc[i]['Sys_ID']]['DivisionID'].values[0]
                MeterLoop = dfsDict['tbl_Device'].loc[i]['MeterLoop']
                S_Parameter_Name = dfsDict['Parameter_Name'].loc[j]['S_Parameter_Name']
                dfsDict['tbl_Device_Tag'].loc[idx]['TagName'] = searchTagName(dfsDict, DivisionID, MeterLoop, S_Parameter_Name)
            else:
                dfsDict['tbl_Device_Tag'].loc[idx]['TagName'] = str(dfsDict['tbl_Device'].loc[i]['Sys_ID']) + '.C.' + dfsDict['Parameter_Name'].loc[j]['Parameter_Name']
            ## Parameter_Name
            dfsDict['tbl_Device_Tag'].loc[idx]['Parameter_Name'] = dfsDict['Parameter_Name'].loc[j]['Parameter_Name']
            ## Caption
            dfsDict['tbl_Device_Tag'].loc[idx]['Caption'] = dfsDict['tbl_Device'].loc[i]['Caption'] + '_' + dfsDict['Parameter_Name']['Caption'].loc[j]
            ## Real
            dfsDict['tbl_Device_Tag'].loc[idx]['Real'] = 1 if dfsDict['Parameter_Name'].loc[j]['VirtualTag'] == 0 else 0
            ## ScaleFactor
            dfsDict['tbl_Device_Tag'].loc[idx]['ScaleFactor'] = dfsDict['Parameter_Name'].loc[j]['ScaleFactor']
            ## Report
            dfsDict['tbl_Device_Tag'].loc[idx]['Report'] = dfsDict['Parameter_Name'].loc[j]['Report']
            ## Unit
            dfsDict['tbl_Device_Tag'].loc[idx]['Unit'] = dfsDict['Parameter_Name'].loc[j]['Unit']
            ## ShowMap
            dfsDict['tbl_Device_Tag'].loc[idx]['ShowMap'] = dfsDict['Parameter_Name'].loc[j]['ShowMap']
            ## The relative parameter of Vibration
            dfsDict['tbl_Device_Tag'].loc[idx]['Vibration_SPC'] = 0
            dfsDict['tbl_Device_Tag'].loc[idx]['Vibration_SPC_Alarm'] = 0
            dfsDict['tbl_Device_Tag'].loc[idx]['Vibration_Spectrum'] = 0
            dfsDict['tbl_Device_Tag'].loc[idx]['Vibration_Spectrum_Alarm'] = 0
            # print(dfsDict['tbl_Device_Tag'].loc[idx])
            idx += 1

    return dfsDict['tbl_Device_Tag']

if __name__ == '__main__':
    xlsx_FileName = r'C:\Users\970360\Desktop\SETW_CPDC_PowerSCADA\電表_sql表設定_20190903.xlsx'
    dfsDict = pd.read_excel(xlsx_FileName, sheet_name=['tbl_Division', 'tbl_Device', 'tbl_DivisionDeviceMapping', 'tbl_Device_Tag', 'Parameter_Name', 'TagName'])

    tbl_Device_Tag = get_tbl_Device_Tag(dfsDict)
    tbl_Device_Tag.to_csv("tbl_Device_Tag.csv", index=None, encoding='utf_8_sig')

