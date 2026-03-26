from ..MSPC import Logger
import pandas as pd
import numpy as np
class Model(object):
    modeluid = 0
    def __init__(self, inputhbasetags, outputhbasetags = [], outputsqltags = [], persistentsize = 1):
        self.logger = Logger.Logger.logger.logger
        self.currentTime = None
        self.inputhbasetags = inputhbasetags
        self.outputsqltags = outputsqltags
        self.outputhbasetags = outputhbasetags
        self.predResult = None
        self.data = None
        self.__validtime = False
        self.modeluid = Model.modeluid
        Model.modeluid += 1
        if persistentsize <=0 :
            persistentsize = 1
        self.__persistentsize = persistentsize

    def getEvalationTime(self):
        return self.currentTime  
        
    def getInputHBaseTags(self):
        return self.inputhbasetags
    
    def getOutputHBaseTags(self):      
        return self.outputhbasetags    
    
    def getOutputMysqlTags(self):      
        return self.outputsqltags  
    
    def __update_time(self, calculatedTime):
        if calculatedTime is None or len(calculatedTime) == 0:
            self.__validtime = False
        else:
            calculatedTime = calculatedTime[-1]
            if self.currentTime is None or calculatedTime > self.currentTime:
                self.currentTime = calculatedTime
                self.__validtime = True
            else:
                self.__validtime = False
        
        
    def updateDataHbaseRes(self, res):
        columns = self.outputhbasetags # + self.outputsqltags
        datares = pd.DataFrame(np.array([[np.nan]*len(columns)]),
            columns = columns ,index = res.index)
        try:
            datares = res[columns]
            #self.data.loc[self.data.iloc[-1].index, datares.columns] = datares             
        except Exception as e:
            print(e.args)
            self.logger.error("update Res:" + str(e.args))
        if self.data is None:
            self.data = datares
        else:
            if self.data.index[-1] != datares.index[-1]:
                self.data = pd.concat([self.data,datares],axis=0)
            else:
                for i,col in enumerate(columns):
                    rowindex = self.data.iloc[-1:].index
                    self.data.loc[rowindex,col] = datares.iloc[-1:,i].values
            print(self.data.index)

    
    def persistentdata(self, peristentdf):     
        if self.data is None:
            self.data  = peristentdf 
        elif self.data.index[-1] != peristentdf.index[-1]:
            self.data = pd.concat([self.data, peristentdf], axis=0, sort=True)
        else:
            #update persistent data
            cols = list(peristentdf.columns)
            self.data.loc[:,cols] = peristentdf
        if (len(self.data) > self.__persistentsize + 1):
            self.data.drop(self.data.index[:1], inplace = True)         
        return self.data

    def hasEvaluated(self):
        self.__validtime = True
        return not self.__validtime

    def predict(self, data):
        ctime = data.index
        self.__update_time(ctime)
        return (None, None)
    