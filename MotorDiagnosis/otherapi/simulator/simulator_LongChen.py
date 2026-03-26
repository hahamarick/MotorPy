from MotorDiagnosis.otherapi.api.vib_lib import *
from MotorDiagnosis.MotorDiagnosisImpl.Configure import Configure
from MotorDiagnosis.MotorDiagnosisImpl import HBaseSource

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import datetime

VibrationNameList = ['Accel', 'Vel', 'Displ', 'Crest_factor', 'Bearing', 'time', 'Power_1', 'Feature_Spectrum']

def getLongChenData(idx, i):
    global DATA
    global ParameterNumber
    LabelList = [label for label in DATA.keys()]
    IndexData = int(idx)
    return DATA[LabelList[i % ParameterNumber + 1]][IndexData]

def SignalSimulator(TimeStamp, idx, i=3):
    signal = getLongChenData(idx, i)
    sampling = signal.shape[0]
    Freq1X = 30

    ## Get signal
    signal += np.random.randn(signal.shape[0]) / 5

    ## Acc spectrum calculation
    Frequency, AccSpectrum = fft_cal(signal, sampling)

    ## Vel spectrum calculation
    VelSpectrum = acc2vel(Frequency, AccSpectrum)

    ## Disp spectrum calculation
    DispSpectrum = acc2disp(Frequency, AccSpectrum)

    ## Acc OA value calculation
    AccOA = OAcal(Frequency, AccSpectrum)

    ## Vel OA value calculation
    VelOA = OAcal(Frequency, VelSpectrum)

    ## Disp OA value calculation
    DispOA = OAcal(Frequency, DispSpectrum)

    ## Crest Factor value calculation
    CFValue = CrestFactor(VelSpectrum)

    ## Bearing overall value calculation
    BearingOverallValue = OAcal(Frequency, VelSpectrum, FreqMin=10, FreqMax=3000, NBF=1.0)

    ## Feature Extract
    [FrequencyFeatureOctaveBasic, FreqExtractFrequency, FreqExtractValue] = FrequencyExtraction(Frequency, AccSpectrum, Freq1X)

    ## Result output
    VibrationInformation = {'TimeStamp': TimeStamp,
                            VibrationNameList[0]: AccOA,
                            VibrationNameList[1]: VelOA,
                            VibrationNameList[2]: DispOA,
                            VibrationNameList[3]: CFValue,
                            VibrationNameList[4]: BearingOverallValue,
                            VibrationNameList[5]: signal,
                            VibrationNameList[6]: np.hstack((AccSpectrum)),
                            VibrationNameList[7]: np.hstack((FrequencyFeatureOctaveBasic, np.hstack((FreqExtractFrequency, FreqExtractValue))))
                            }
    return VibrationInformation

if __name__ == '__main__':
    Hbase_Flag = True
    LoadPath = r'C:\Users\970360\PycharmProjects\vibration_api\data\longchen\signal.csv.npy'
    DATA = np.load(LoadPath).all()

    ## Read TagList
    df = pd.read_csv(r'C:\Users\970360\PycharmProjects\MotorPy\MotorDiagnosis\otherapi\SqlServerTable\tbl_TOUFEN\tbl_Device_Tag.csv')
    TagNameList = df['TagName'].values

    ## hbase setting
    config = Configure()
    hbasesource = HBaseSource.HbaseSource(config.hbase)

    EpisodeNumber = 88
    ParameterNumber = len(VibrationNameList)
    SamplingNumber = 907
    RawData = []
    IdxStart = 0
    for idx in range(IdxStart, SamplingNumber):
        dt = datetime.datetime(2019, 1, 1, 0, 0, 0) + datetime.timedelta(minutes=60 * idx)
        TimeStamp = datetime.datetime.strftime(dt, "%Y%m%d%H%M%S")
        print("TimeStamp = {}, idx = {}".format(TimeStamp, idx))
        for i in range(EpisodeNumber):
            RawData = SignalSimulator(TimeStamp, idx, i)
            KeyList = [key for key in RawData.keys()][1:]
            for j in range(0, ParameterNumber):
                TagName = TagNameList[i * 8 + j]
                TagValue = RawData[KeyList[j]].tolist()
                if isinstance(TagValue, list):
                    TagValue = [float('%.4f' % data) for data in TagValue]
                    TagValue = ",".join(str(x) for x in TagValue)
                else:
                    TagValue = float('%.4f' % TagValue)
                    TagValue = str(TagValue)

                if TagNameList[i * 8 + j].split('.')[1] in ['Power_1']:
                    hbasesource.writeToHbase([(TagName, TagValue)], TimeStamp)

    if False:
        plt.figure(figsize=(8, 4))
        plt.subplot(211)
        plt.plot(RawData['Time_Waveform'])
        plt.xlabel(u"time(s)")
        plt.title(u"Time Wave")
        plt.subplot(212)
        plt.plot(RawData['Auto_Spectrum'][np.int(RawData['Auto_Spectrum'].shape[0] / 2):])
        plt.xlabel(u"Frequency(Hz)")
        plt.subplots_adjust(hspace=0.4)
        plt.show()


