from .Model import Model
from ..MSPC.LatentGoModelLoading import LatentGoModelLoading
from ..MSPC.Util import convertSQLTimeFormat,convertHbaseTimePostfix,appendHbaseTimeToTag
from ..MotorDiagnosisImpl.AlarmEvent import AlarmEvent
from ..MotorDiagnosisImpl.Util import Util
import pandas as pd
import numpy as np
class ARPredModel(Model):
    def __init__(self, hbaseinputtags, configure, predlimitvalueupperbound, hbasesource, fitpoints = 10):
        assert(len(hbaseinputtags) == len(predlimitvalueupperbound))
        assert(len(set.intersection(set(hbaseinputtags),set(predlimitvalueupperbound.keys()))) == len(hbaseinputtags))
        self.__arorder = configure.arconfig['arorder']
        if fitpoints <= configure.arconfig['fitpoints']:
            fitpoints = configure.arconfig['fitpoints']
        self.__fitpoints = fitpoints
        self.__hbasesource = hbasesource
        self.__predpoints = configure.arconfig['arpredpoints']
        self.__calculateTags = []
        self.predlimitvalueupperbound = predlimitvalueupperbound
        self.configure = configure
        inputhbasetags = hbaseinputtags
        #dynamic assignment
        outputhbasetags = []
        outputsqltags = []
        self.__no_lag_tags = inputhbasetags
        super(ARPredModel, self).__init__(inputhbasetags, outputhbasetags, outputsqltags, self.__fitpoints)

    def __get_data_withfitpoints(self, data):
        indices = data.iloc[-(self.__fitpoints):].index
        count = len(indices)
        lagdatav = np.array([[np.nan] * len(self.__no_lag_tags) * count]).reshape(count,len(self.__no_lag_tags))
        lagdata = pd.DataFrame(lagdatav, columns = self.__no_lag_tags, index = indices)
        try:
            indices = data.iloc[-(self.__fitpoints):].index
            lagdata = data.loc[indices, self.__no_lag_tags]
        except Exception:
            pass
        return lagdata

    def __getandupdatedata(self, data):
        newdata = pd.DataFrame(np.array([[np.nan]*len(self.__no_lag_tags)]), columns = self.__no_lag_tags ,index = data.index)
        try:
            existeddata = list(set.intersection(set(data.columns),set(self.__no_lag_tags)))
            newdata.loc[:,existeddata] = data[existeddata]
        except Exception:
            pass
        return super(ARPredModel, self).persistentdata(newdata)

    #set alarmedtags tags that should be used to calculate prediction
    def setcalculateTags(self, cacluatedTags):
        self.__calculateTags = cacluatedTags

    def getDataFromHbase(self, timestamps):
        return self.__hbasesource.getRangeDataFromHbase(self.__calculateTags, timestamps, self.configure.samplingTimeMin, self.__fitpoints * 144)

    def predict(self, currentdata):
        super(ARPredModel, self).predict(currentdata)
        if (len(currentdata) == 0 or self.hasEvaluated()):
            return (None,None)

        FromHBase = True
        if FromHBase:
            #get data from hbase directly without persistenting it
            current_data_expand_lagsx = self.getDataFromHbase(currentdata.index[-1])
            #merge data
            if current_data_expand_lagsx is not None:
                if not currentdata.index[-1] in current_data_expand_lagsx.index:
                    current_data_expand_lagsx = pd.concat([current_data_expand_lagsx, currentdata[self.__calculateTags]])
            else:
                current_data_expand_lagsx = currentdata[self.__calculateTags]
        else:
            #add lag and update stored data
            oridata = self.__getandupdatedata(currentdata)
            #get used data for current time from data (include lag)
            current_data_expand_lagsx = self.__get_data_withfitpoints(oridata)


        #ToHbase
        hbaseresdata = []
        hbaserescols = []

        #ToSQL
        violatedtimepred = []
        violatedcols = []

        cal_cols = set.intersection(set(current_data_expand_lagsx.columns),set(self.__calculateTags))
        timestamp = convertHbaseTimePostfix(currentdata.index[-1])

        ## modified predict model
        # current_data_expand_lagsx = pd.DataFrame((current_data_expand_lagsx.values.astype(np.float)), columns=current_data_expand_lagsx.columns, index=current_data_expand_lagsx.index)
        # current_data_expand_lagsx = current_data_expand_lagsx.fillna(method='ffill')
        # current_data_expand_lagsx = current_data_expand_lagsx.resample("H").mean().fillna(method='ffill')
        current_data_expand_lagsx = current_data_expand_lagsx.apply(pd.to_numeric)
        current_data_expand_lagsx = current_data_expand_lagsx.resample("{}".format(self.configure.arconfig['resampling'])).mean().fillna(method='ffill')

        for col in cal_cols:
            if (currentdata[col].isnull().values.any()):
                res = None
            else:
                try:
                    res = LatentGoModelLoading.predictARModel2(current_data_expand_lagsx.loc[:,[col]], 1, self.__arorder, self.__predpoints, self.logger)
                except:
                    res = None

            colpreds = [col + "_pred", col + "_real", col + "_time"]
            sqlcolpreds = ','.join([appendHbaseTimeToTag(colpred, timestamp) for colpred in colpreds])
            if res is not None:
                hbaserescols.append(colpreds[0])
                hbaseresdata.append(Util.convert1DNumpyToStr(res.values.reshape(-1)))
                violatedtimepred.append(AlarmEvent.getPredictionviolateTime(res, self.predlimitvalueupperbound[col], self.currentTime))
                violatedcols.append(col)
                hbaserescols.append(colpreds[1])
                hbaseresdata.append(Util.convert1DNumpyToStr(current_data_expand_lagsx.loc[:,col].values.reshape(-1)))
                hbaserescols.append(colpreds[2])
                hbaseresdata.append(','.join([convertSQLTimeFormat(time) for time in list(res.index)]))
                violatedtimepred.append(sqlcolpreds)
                violatedcols.append(col + "_predcol")
            else:
                hbaserescols.append(colpreds[0])
                hbaseresdata.append("")
                violatedtimepred.append("")
                violatedcols.append(col)
                hbaserescols.append(colpreds[1])
                hbaseresdata.append("")
                hbaserescols.append(colpreds[2])
                hbaseresdata.append("")
                violatedtimepred.append(sqlcolpreds)
                violatedcols.append(col + "_predcol")

        hbasedf = pd.DataFrame([hbaseresdata], columns = hbaserescols, index = currentdata.index)
        sqldf = pd.DataFrame([violatedtimepred], columns = violatedcols)

        self.outputhbasetags = hbaserescols
        self.outputsqltags = violatedcols
        return hbasedf, sqldf