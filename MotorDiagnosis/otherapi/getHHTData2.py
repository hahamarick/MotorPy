import sys
import os
sys.path.append(os.getcwd().replace('\\MotorDiagnosis\\otherapi', ''))

from MotorDiagnosis.MotorDiagnosisImpl.Configure import Configure
from MotorDiagnosis.MotorDiagnosisImpl import HBaseSource
from MotorDiagnosis.MotorDiagnosisImpl import SQLSource
import datetime
import numpy as np
import pandas as pd
import scipy.signal.signaltools as sigtool
import matplotlib.pyplot as plt
import os

class HHTSource(object):
    def __init__(self, freq_wide=1):
        self.freq_wide = freq_wide

    def over_limit(self, data, up_limit):
        result = np.zeros((data.shape[0], data.shape[1]), dtype=np.float32)
        for i in range(data.shape[0]):
            for j in range(data.shape[1]):
                if data[i][j] >= up_limit[j]:
                    result[i][j] = 1
        return result

    def envelop(self, xs):
        analytic_signal = sigtool.hilbert(xs)
        return np.abs(analytic_signal)

    def limit_range(self, up_limit, freq_range=5):
        num = int(up_limit.shape[0] / freq_range)
        for i in range(num):
            up_limit[i * freq_range : (i + 1) * freq_range] = np.max(up_limit[i * freq_range : (i + 1) * freq_range])
        if up_limit.shape[0] % freq_range != 0:
            up_limit[(i + 1) * freq_range:] = np.max(up_limit[(i + 1) * freq_range:])
        return up_limit

    def monitor_test(self, DataSet, up_limit):
        result = self.over_limit(DataSet, up_limit)
        return np.sum(result, axis=1)


    def limit_plot(self, ds, index, up_limit):
        plt.figure()
        plt.plot(ds[index, :], 'bo', ms=1)
        plt.step(step, up_limit, color="r", linestyle="-", linewidth=3)

    def envelop_plot(self, DataSet, up_limit, msg=""):
        step = np.arange(0, up_limit.shape[0] * self.freq_wide, self.freq_wide) + (0.5 * self.freq_wide)
        x_min = 0
        x_max = np.max(step)
        y_min = np.min(DataSet)
        y_max = np.max(DataSet) + 0.1

        plt.figure()
        plt.subplot(2, 1, 1)
        plt.step(step, up_limit, color="r", linestyle="-", linewidth=3)
        for i in range(DataSet.shape[0]):
            plt.plot(step, DataSet[i, :], 'bo', ms=1)
        plt.axis([x_min, x_max, y_min, y_max])
        plt.title(msg + " of DataSet")
        plt.show()

def LoadDatasSet(csvFileName, header_flag=None, index_col_flag=None):
    df = pd.read_csv(csvFileName, header=None, index_col=None)
    Head = df.values[0, :][1:]
    Index = df.values[:, 0][1:]
    DataSet = df.values[1:, 1:]
    return Head, Index, DataSet

def getHHTdata(hhtsource, DataSet, FIGURE_FLAG=False, CalculateTest=False, sigma=3):
    ## SPC envelop calculation
    DataSet_mc = np.mean(DataSet, axis=0)
    Xstd = np.std(DataSet, axis=0)
    up_limit_SPC = DataSet_mc + sigma * Xstd
    up_limit_SPC = hhtsource.limit_range(up_limit_SPC, hhtsource.freq_wide)
    if FIGURE_FLAG:
        hhtsource.envelop_plot(DataSet, up_limit_SPC, msg="SPC Envelop")

    ## Max envelop calculation
    biases = sigma * np.std(DataSet, axis=0)
    up_limit_MAX = np.max(DataSet, axis=0) + biases
    up_limit_MAX = hhtsource.limit_range(up_limit_MAX, hhtsource.freq_wide)
    if FIGURE_FLAG:
        hhtsource.envelop_plot(DataSet, up_limit_MAX, msg="MAX Envelop")

    ## HHT envelop calculation
    DataSet_mc = np.mean(DataSet, axis=0)
    DataSet_env = np.zeros_like(DataSet)
    for i in range(DataSet.shape[0]):
        DataSet_env[i, :] = hhtsource.envelop(DataSet[i, :] - DataSet_mc)

    biases = sigma * np.std(DataSet, axis=0)
    up_limit_HHT = np.max(DataSet_env, axis=0) + DataSet_mc + biases
    up_limit_HHT = hhtsource.limit_range(up_limit_HHT, hhtsource.freq_wide)
    if FIGURE_FLAG:
        hhtsource.envelop_plot(DataSet, up_limit_HHT, msg="Envelop")

    if FIGURE_FLAG:
        plt.figure()
        plt.plot(up_limit_SPC, 'b', label='SPC')
        plt.plot(up_limit_MAX, 'r', label='MAX')
        plt.plot(up_limit_HHT, 'g', label='HHT')
        plt.title("SPC vs MAX vs HHT")
        plt.legend()
        plt.show()

    ## data testing
    if CalculateTest:
        result_SPC = hhtsource.monitor_test(DataSet, up_limit_SPC)
        result_MAX = hhtsource.monitor_test(DataSet, up_limit_MAX)
        result_HHT = hhtsource.monitor_test(DataSet, up_limit_HHT)

        plt.figure()
        step = np.arange(0, result_SPC.shape[0])
        plt.step(step, result_SPC, color="b", linestyle="--", linewidth=1, label='SPC')
        plt.step(step, result_MAX, color="r", linestyle="-", linewidth=1, label='MAX')
        plt.step(step, result_HHT, color="g", linestyle="-", linewidth=1, label='envelope')
        plt.title("SPC vs MAX vs HHT")
        plt.legend()
        plt.show()

    return up_limit_SPC, up_limit_MAX, up_limit_HHT

def __transformData(df, Flag=False):
    VariableList = df.values
    TagVariableName = []
    TimeStamps = []
    if Flag:
        rawdata = np.zeros((VariableList.shape[0], int(len(VariableList[0].split(',')) / 2)), dtype=np.float32)
    else:
        rawdata = np.zeros((VariableList.shape[0], len(VariableList[0].split(','))), dtype=np.float32)

    for i in range(VariableList.shape[0]):
        timestamp = df.index[i]
        TimeStamps.append(timestamp.strftime('%Y-%m-%d %H:%M:00'))
        if Flag:
            ret = np.array(np.float32(VariableList[i].split(',')))
            rawdata[i,] = ret[int(ret.shape[0] / 2) :]
        else:
            rawdata[i, ] = np.array(np.float32(VariableList[i].split(',')))

    return TimeStamps, TagVariableName, rawdata

if __name__ == '__main__':
    ## setting parameter
    FreqRange = 10000  # CPDC_TOUFEN
    freq_wide = 15  # CPDC_TOUFEN
    LenHHT = 12801  # CPDC_TOUFEN

    ## get HBase data
    timestamp = datetime.datetime(2019, 12, 6, 0, 0, 0)
    # timestamp = datetime.datetime.now()
    SamplingNumbers = int(3 * 144)
    SaveFlag = True

    ## Loading setting
    xmlFileName = r'D:\ITRI\MotorPy\config.xml'
    config = Configure(xmlFileName)
    hhtsource = HHTSource(freq_wide)
    hbasesource = HBaseSource.HbaseSource(config.hbase)
    sqlsource = SQLSource.SQLSource(config.sql)

    ## get Table from SQL
    tablename = 'tbl_Device_Tag'
    tags = ['Device_Sys_ID', 'TagName', 'Parameter_Name', 'Location', 'Direction', 'Vibration_Spectrum']
    Parameter_Name = 'Auto_Spectrum'
    dfSQL = sqlsource.getDataFrameFromSQL(tags, tablename, whereStatement=None)
    tags = dfSQL[(dfSQL['Parameter_Name'] =='Auto_Spectrum') & (dfSQL['Device_Sys_ID']==9031)]['TagName'].values.tolist()

    dfAll = {}
    for idx, tag in enumerate(tags):
        Device_Sys_ID = dfSQL[dfSQL['TagName']==tags[idx]]['Device_Sys_ID'].values[0]
        Location = dfSQL[dfSQL['TagName']==tags[idx]]['Location'].values[0]
        Direction = dfSQL[dfSQL['TagName']==tags[idx]]['Direction'].values[0]

        df = hbasesource.getRangeDataFromHbase(tag, timestamp, float(config.samplingTimeMin), SamplingNumbers)

        if df is not None:
            print("Tag Name = {}, DataLen = {}".format(tags[idx], df.shape[0]))
            TimeStamps, _, rawdata = __transformData(df[tag], Flag=False)
            #up_limit_SPC, up_limit_MAX, up_limit_HHT = getHHTdata(hhtsource, rawdata)

            #df = pd.DataFrame(np.vstack([np.array(Device_Sys_ID, dtype=np.int32).repeat(up_limit_HHT.shape[0]),
            #                             np.array(Location, dtype=np.str).repeat(up_limit_HHT.shape[0]),
            #                             np.array(Direction, dtype=np.str).repeat(up_limit_HHT.shape[0]),
            #                             np.array(range(0, up_limit_HHT.shape[0]), dtype=np.float32) * (FreqRange / (up_limit_HHT.shape[0] - 1)),
            #                             up_limit_HHT]).T,
            #                  columns=['Device_Sys_ID', 'Location', 'Direction', 'Freq', 'Limit'])
            ### save rawdata
            if SaveFlag:
                filepath = r"D:\ITRI\MotorPy\data\HHTRawdata\{}".format(timestamp.strftime('%Y%m%d'))
                if not os.path.isdir(filepath):
                    os.makedirs(filepath)
                #pd.DataFrame(rawdata, index=TimeStamps, columns=np.array(range(0, LenHHT), dtype=np.float32) * (FreqRange / (LenHHT - 1))).to_csv(
                #os.path.join(r"D:\ITRI\MotorPy\data\HHTRawdata", "rawdata_{}.csv".format(tags[idx])), index=True)
                pd.DataFrame(rawdata, index=TimeStamps, columns=np.array(range(0, LenHHT), dtype=np.float32) * (FreqRange / (LenHHT - 1))).to_pickle(
                os.path.join(r"D:\ITRI\MotorPy\data\HHTRawdata\{}".format(timestamp.strftime('%Y%m%d')), "rawdata_{}.plk".format(tags[idx])))
        else:
            print("Tag Name = {}, DataLen = {}".format(tags[idx], None))
            up_limit_HHT = np.zeros(LenHHT)

        #if idx == 0:
        #    dfAll = df
        #else:
        #    dfAll = pd.concat([dfAll, df], axis=0, ignore_index=True)

    ## save result
    #csvFileName = os.path.join(r"D:\ITRI\MotorPy\data\HHTRawdata", "tbl_Vibration_Freq_Limit.csv")
    #dfAll.to_csv(csvFileName, index=None)



