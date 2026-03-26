import numpy as np
from ..MSPC import Logger

class VibDiagnositc:
    __mfCn = 7
    __diagType = 4
    __modelSingalInputCount = 30
    __singalSensorInputCount = 60
    __diagSheet = [[0.00, 1.00, 0.00, 0.15, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00],
        [0.00, 1.00, 0.00, 0.60, 0.00, 0.20, 0.00, 0.00, 0.00, 0.00],
        [0.00, 0.80, 0.00, 1.00, 0.00, 0.80, 0.10, 0.20, 0.00, 1.00],
        [0.40, 1.00, 0.30, 0.40, 0.30, 0.40, 0.30, 0.30, 0.20, 0.00]]

    @staticmethod
    def __debugprint(debugVector):
        #print(debugVector)
        Logger.Logger.logger.logger.debug(debugVector)
    
    @staticmethod
    def __mfCalfun(val, minValue, midValue, maxValue, typei):
        ## left
        if (typei) == 0:
            if val <= midValue:
                return 1
            elif val >= maxValue:
                return 0
            else:
                return np.double((maxValue - val) / (maxValue - midValue))
    
        ## middle
        if typei == 1:
            if val <= minValue or val >= maxValue:
                return 0
            elif val >= minValue and val <= midValue:
                return (val - minValue) / (midValue - minValue)
            elif val > midValue and val <= maxValue:
                return (val - midValue) / (maxValue - midValue)
            else:
                return 0
    
        ## right
        if typei == 2:
            if val <= minValue:
                return 0
            elif val >= midValue:
                return 1
            else:
                return (val - midValue) / (midValue - minValue)
            
    @staticmethod
    def __defuzzifierfun(fuzzyArray, row, col):
        resultVector = np.zeros((col, ), dtype=np.double)
        tempValue = 0.0
        for j in range(col):
            for i in range(row):
                tempValue = tempValue + fuzzyArray[i][j] * ((i + 1) / (row))
                # print("tempValue=%2.2f, fuzzyArray=%2.2f, %2.2f\n", %(tempValue, fuzzyArray[i][j], ((double)(i/(row+1)))))
            resultVector[j] = tempValue
            tempValue = 0
    
        return resultVector
    
    ## Eculidean distance function
    @staticmethod
    def __eculideanfun(distVector, centVector, col):
        tempValue = 0
        for i in range(col):
            tempValue = tempValue + (distVector[i] - centVector[i]) * (distVector[i] - centVector[i])
            # print("i = %d, V1 = %2.2f, V2 = %2.2f, R = %2.2f\n", %(i, distVector[i], centVector[i], tempValue))
        resultValue = np.sqrt(tempValue)
        return resultValue
    
    @staticmethod
    def calMSPCDisgnosticValue(raw_data, Accelerator, signalType=1, DEBUG=False):
        """
            param raw_data:
            param signalType: signalType= that raw_data is Vibration Sensor Feature Spectrum
            param DEBUG:
            return:
            """
        FeatureVectorVariables = np.array([0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4, 5, 6])
        idx = np.int(raw_data.shape[0] / 3)
        FrequencyFeatureOctaveBasic =raw_data[0:idx]
        FreqExtractFrequency = raw_data[idx:2*idx]
        FreqExtractValue = raw_data[2*idx:]
    
        ## Judge Feature vector variables is in FrequencyFeatureOctaveBasic
        FeatureVectorVariables = np.around(FeatureVectorVariables, decimals=1).tolist()
        FrequencyFeatureOctaveBasic = np.around(FrequencyFeatureOctaveBasic, decimals=2).tolist()
        if not set(FeatureVectorVariables).issubset(FrequencyFeatureOctaveBasic):
            print("INPUT DATA FAILURE!")
            return -1
    
        VariableIndex = [FrequencyFeatureOctaveBasic.index(label) for label in FeatureVectorVariables]
        VariableVector = FreqExtractValue[VariableIndex]
        FreqencyVector = FreqExtractFrequency[VariableIndex]
        featureCn = len(VariableIndex)
    
        if DEBUG:
            print("signalVector")
            VibDiagnositc.__debugprint(VariableVector)
    
        featureVector = np.zeros((featureCn), dtype=np.double)
        if signalType == 1:
            if Accelerator == 1:
                for i in range(featureCn):
                    featureVector[i] = VariableVector[i] * 9.8 * 1000 / (2.0 * np.pi * FreqencyVector[i])
            else:
                for i in range(featureCn):
                    featureVector[i] = VariableVector[i]
    
        # elif signalType == 2:
        #     for i in range(featureCn):
        #         featureVector[i] = speVector[i]
        #
        # elif signalType == 3:
        #     for i in range(featureCn):
        #         featureVector[i] = tsqrtVector[i]
        #
        # else:
        #     featureVector = np.random.rand((featureCn))
    
        if DEBUG:
            print('feautreVecotr')
            VibDiagnositc.__debugprint(featureVector)
    
        ## noraml
        featureNormalVector = featureVector / featureVector.max()
    
        ## (2X > 1X) feature extraction
        if featureNormalVector[3] > featureNormalVector[1]:
            featureNormalVector[featureCn - 1] = 1
        else:
            featureNormalVector[featureCn - 1] = 0
    
        if DEBUG:
            print('featureNomramlVector')
            VibDiagnositc.__debugprint(featureNormalVector)
    
        ## cal membershiop function
        mfLen = 1.0 / (VibDiagnositc.__mfCn + 1)
        mfArray = np.zeros((VibDiagnositc.__mfCn, featureCn), dtype=np.double)
        for j in range(featureCn):
            for i in range(VibDiagnositc.__mfCn):
                if i == 0:
                    mfArray[i][j] = VibDiagnositc.__mfCalfun(featureNormalVector[j], i * mfLen, (i + 1) * mfLen, (i + 2) * mfLen, 0)
                elif i == (VibDiagnositc.__mfCn - 1):
                    mfArray[i][j] = VibDiagnositc.__mfCalfun(featureNormalVector[j], i * mfLen, (i + 1) * mfLen, (i + 2) * mfLen, 2)
                else:
                    mfArray[i][j] = VibDiagnositc.__mfCalfun(featureNormalVector[j], i * mfLen, (i + 1) * mfLen, (i + 2) * mfLen, 1)
    
        if DEBUG:
            print('mfArray')
            VibDiagnositc.__debugprint(mfArray)
    
        ## cal defuzzyVector
        defuzzyVector = VibDiagnositc.__defuzzifierfun(mfArray, VibDiagnositc.__mfCn, featureCn)
    
        if DEBUG:
            print("defuzzyVector")
            VibDiagnositc.__debugprint(defuzzyVector)
    
        ## Diagnostic method TYPE I
        ## cal diagArray
        diagArray = np.zeros((VibDiagnositc.__diagType, featureCn))
        for i in range(VibDiagnositc.__diagType):
            for j in range(featureCn):
                diagArray[i][j] = VibDiagnositc.__diagSheet[i][j]
    
        if DEBUG:
            print("diagArray")
            VibDiagnositc.__debugprint(diagArray)
    
        ## cal Euclidean distance
        diagResultVector = np.zeros((VibDiagnositc.__diagType), dtype=np.double)
        for i in range(VibDiagnositc.__diagType):
            tempVector = diagArray[i, 0:featureCn]
            diagResultVector[i] = VibDiagnositc.__eculideanfun(defuzzyVector, tempVector, featureCn)
    
        if DEBUG:
            print("diagResultVector")
            VibDiagnositc.__debugprint(diagResultVector)
    
        ## Normailize diagResultVector
        diagResultNormalVector = diagResultVector / diagResultVector.max()
    
        if DEBUG:
            print("diagResultNormalVector")
            VibDiagnositc.__debugprint(diagResultNormalVector)
    
        # return np.around(diagResultNormalVector, decimals=3)
        return np.argmax(diagResultNormalVector) + 1


if __name__ == '__main__':
    # import happybase
    # # Open connection
    # connection = happybase.Connection('140.96.50.175')
    # table = connection.table('Vibration_CPDC_TOUFEN')
    # TagName = b'GTECH.9074.GO.H.Feature_Spectrum-20190101000000'
    # raw_data = np.array(str(table.row(TagName)[b'Data:StrValue'], encoding='utf-8').split(','), dtype=np.float)
    #
    # # Close connection
    # connection.close()
    #
    # Accelerator = 1
    # Diagnosticflow = VibDiagnositc()
    # ret = Diagnosticflow.calMSPCDisgnosticValue(raw_data, Accelerator)

    import numpy as np
    csvFileName = r'C:\Users\970360\PycharmProjects\MotorPy\data\other\data.csv'
    rawdata = np.genfromtxt(csvFileName, delimiter=',')
    Diagnosticflow = VibDiagnositc()