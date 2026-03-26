import numpy as np
import matplotlib.pyplot as plt
import xml.etree.ElementTree as ET
import pandas as pd

## 模擬訊號生成
def signal_simulation(SamplingRate, Vib_INFO, Noise_INFO=None):
    t = np.arange(0, 1.0, 1.0 / SamplingRate)
    signal = np.zeros((SamplingRate, ))
    for amp, freq in zip(Vib_INFO['amp'], Vib_INFO['freq']):
        signal = signal + (amp * np.sin(2 * np.pi * freq * t))
    if Noise_INFO != None:
        for mu, sigma in zip(Noise_INFO['mu'], Noise_INFO['sigma']):
            signal = signal + np.random.normal(mu, sigma, SamplingRate)
    return signal

## 頻譜轉換
def fft_cal(xs, SampleRage):
    xf = np.fft.fft(xs) / (SampleRage)
    freqs = np.linspace(0, SampleRage / 2, int(SampleRage / 2 + 1))
    #xfp = 20 * np.log10(np.clip(np.abs(xf)f, 1e-20, 1e100))
    xfp = 2 * np.abs(xf)
    return freqs, xfp[0:int(SampleRage / 2 + 1)]

## 計算x與y相關係數，lag步
def signal_corr(x, y, lag=0):
    corrVector = np.zeros(lag)
    for i in range(lag):
        tmp1 = x[0 : len(x) - i]
        tmp2 = y[i : len(y)]
        corrVector[i] = np.corrcoef(tmp1, tmp2)[0][1]
    return corrVector, tmp1, tmp2

## 計算時域特徵
def statistic_feature(signal):
    Xmean = np.mean(signal, axis=0)
    Xstd = np.std(signal, axis=0)
    Xmax = np.max(signal, axis=0)
    Xmin = np.min(signal, axis=0)
    Xvar = np.var(signal, axis=0)
    Xrms = np.sqrt(np.mean(np.square(signal), axis=0))
    return [Xmean, Xmin, Xmax, Xrms, Xstd, Xvar]

##  Accerlation convert veloity spectrum
def acc2vel(Frequency, AccSpectrum):
    VelSpectrum = AccSpectrum * 9.8 * 1000.0 / (2.0 * np.pi * Frequency)
    if VelSpectrum[0] == np.inf or np.isnan(VelSpectrum[0]):
        VelSpectrum[0] = 0
    return VelSpectrum

##  Accerlation convert displement spectrum
def acc2disp(Frequency, AccSpectrum):
    DispSpectrum = AccSpectrum * 9.8 * 1000.0 / (2.0 * np.pi * Frequency)**2
    if DispSpectrum[0] == np.inf or np.isnan(DispSpectrum[0]):
        DispSpectrum[0] = 0
    return DispSpectrum

## 計算OA值
def OAcal(Frequency, Spectrum, FreqMin=10, FreqMax=1000, NBF=1.5):
    index = np.argwhere((FreqMax>=Frequency) & (Frequency>=FreqMin))[:, 0]
    OA = np.sqrt(np.sum(Spectrum[index] ** 2)) / np.sqrt(NBF)
    return OA

## 計算Crest Factor值
def CrestFactor(signal):
    return np.max(np.abs(signal)) / np.sqrt(np.sum(signal**2) / signal.shape[0])

def getEnvelope (inputSignal):
    """
        # Untested, but apart from typos this should work fine
        # No attention paid to speed, just to clarify the algorithm
        # Input signal and output signal are Python lists
        # Listcomprehensions will be a bit faster
        # Numpy will be a lot faster
        # Taking the absolute value
      """
    absoluteSignal = []
    for sample in inputSignal:
        absoluteSignal.append (abs(sample))

    # Peak detection

    intervalLength = 1 # Experiment with this number, it depends on your sample frequency and highest "whistle" frequency
    outputSignal = []

    for baseIndex in range (intervalLength, len (absoluteSignal)):
        maximum = 0
        for lookbackIndex in range (intervalLength):
            maximum = max (absoluteSignal [baseIndex - lookbackIndex], maximum)
        outputSignal.append (maximum)

    return outputSignal

## cal KL divergence
def kl_divergence(P, Q):
    if np.int(P.sum()) != 1 and np.int(Q.sum()) != 1:
        print("P and Q Cumulative Distribution Function is not 1 !")
        return -1
    return -1 * np.sum(P * np.log(Q / P))

## Frequency Extraction
def FrequencyExtraction(Frequency, Spectrum, Freq1X=30, OctaveCn=30, FreqRng=3, FrequencyFeatureOctave=None):
    FrequencyFeatureOctaveBasic = [0.1, 0.2, 0.25, 0.33, 0.43, 0.5, 0.67, 0.75, 0.8, 0.9, 1, 1.5, 2, 2.5, 3, 3.5, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20]
    FreqExtractFrequency = np.zeros(len(FrequencyFeatureOctaveBasic))
    FreqExtractValue = np.zeros(len(FrequencyFeatureOctaveBasic))
    for i in range(FreqExtractValue.shape[0]):
        FreqExtractFrequency[i] = FrequencyFeatureOctaveBasic[i] * Freq1X
        #FreqCnMin = ((i / 2.0 + 0.5) * Freq1X) - FreqRng
        #FreqCnMax = ((i / 2.0 + 0.5) * Freq1X) + FreqRng
        FreqCnMin = FreqExtractFrequency[i] - FreqRng
        FreqCnMax = FreqExtractFrequency[i] + FreqRng
        index = np.argwhere((FreqCnMax >= Frequency) & (Frequency >= FreqCnMin))[:, 0]
        FreqExtractValue[i] = np.max(Spectrum[index])
    return [np.array(FrequencyFeatureOctaveBasic), FreqExtractFrequency, FreqExtractValue]


if __name__ == '__main__':
    SampleRate = 2000
    Amp = 0.05
    Freq1X = 30
    t = np.arange(0, 1.0, 1.0 / SampleRate)
    Signal = Amp * np.sin(2 * np.pi * Freq1X * t)# + Amp / 2.0 * np.sin(2 * np.pi * 2 * Freq1X * t)
    xf = np.fft.rfft(Signal) / SampleRate
    Frequency = np.linspace(0, SampleRate / 2, int(SampleRate / 2 + 1))
    AccSpectrum = 2 * np.abs(xf)
    VelSpectrum = acc2vel(Frequency, AccSpectrum)
    DispSpectrum = acc2disp(Frequency, AccSpectrum)

    plt.figure(figsize=(8, 4))
    plt.subplot(211)
    plt.plot(t, Signal)
    plt.xlabel(u"time(s)")
    plt.title(u"Time Wave")
    plt.subplot(212)
    plt.plot(Frequency, AccSpectrum)
    plt.plot(Frequency, VelSpectrum)
    plt.plot(Frequency, DispSpectrum)
    plt.xlabel(u"Frequency(Hz)")
    plt.subplots_adjust(hspace=0.4)
    plt.show()

    # Acc OA value calculation
    AccOA = OAcal(Frequency, AccSpectrum)

    # Vel OA value calculation
    VelOA = OAcal(Frequency, VelSpectrum)

    # Disp OA value calculation
    DispOA = OAcal(Frequency, DispSpectrum)

    # Crest Factor value calculation
    CFValue = CrestFactor(Signal)

    # Bearing overall value calculation
    BearingOverallValue = OAcal(Frequency, VelSpectrum, FreqMin=10, FreqMax=3000, NBF=1.0)

    # Feature Extract
    FrequencyFeatureOctaveBasic, FreqExtractFrequency, FreqExtractValue = FrequencyExtraction(Frequency, VelSpectrum, Freq1X)

