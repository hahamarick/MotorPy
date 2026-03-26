from ..MSPC.ModifyFactory import ModifyData
from ..MSPC.Util import arrayToString
from ..MSPC.ContributionCalculate import ContributionCalculate
from ..MSPC.ModelDataInit import ModelDataInit
from ..MSPC.PCAPLS import PCAPrediction, PLSPrediction, PLSPredictionException
from ..MSPC.MSPCFaultDiagnosis import MSPCFaultDiagnosis
import xml.etree.cElementTree as ET
from sklearn.linear_model import Ridge
import numpy as np
import pandas as pd
class LatentGoModelLoading:
    @staticmethod
    def loadXMLfile(fileName: str):
        tree = ET.ElementTree(file=fileName)
        return tree.getroot()
    
    @staticmethod
    def initModel(fileName: str, modelidi, samplingTimei = 60, T2Scalingi = 1.0, SPEScalingi = 1.0, SendAlarm=True):
        modelid = modelidi#"MLPVC_A_PLS"
        alarmType = MSPCFaultDiagnosis.MSCPTypeEmun.T2    # MSCPTypeEmun.SPE, MSCPTypeEmun.T2, MSCPTypeEmun
        alarmLimit = MSPCFaultDiagnosis.MSCPLimitEmun.L99  # MSCPLimitEmun.L90, MSCPLimitEmun.L99
        (lbound, ubound) = (-1.7976931348623157e308, 1.7976931348623157e308)       
        factoryName = ""
        plantName = ""
        areaNam = ""
        graphId = ""
        comment =  ""
        modelDescript = ""
        alarmCond = ""  #not used now
        normCond = ""  #not used now
        T2Scaling = T2Scalingi
        SPEScaling = SPEScalingi
        group = "Group1"
        samplingTime = samplingTimei #sec
        groupIndex = 0  #-1 if is not in Group
        tmpLagMap:Dict[str, int] = {}
        hbaseTagBaseName = ""
        #there is no conversion between hbasetag and model tag (only add hbaseTag Name to tag as hbasetag)
        modelNameToTag:(str, Dict[str, str]) = (hbaseTagBaseName, {})       
        modelXML:scala.xml.Elem = LatentGoModelLoading.loadXMLfile(fileName)
        model = ModelDataInit().InitModel(modelXML, fileName, modelid, alarmType, alarmLimit, modelDescript, 
         (lbound, ubound), factoryName, plantName, areaNam, graphId, comment, 
         alarmCond, normCond, T2Scaling, SPEScaling, group, samplingTime, groupIndex,
         modelNameToTag, tmpLagMap) ##tmpLagMap: all tags with max lag of model
        return model      
    
    @staticmethod
    def getXYData(model: ModelDataInit.ModelData) -> np.array:#Tuple2[List[Double],List[Double]]:
        #get group data from model.groupTag
        groupdata = 0 
        if (model.groupTag != None and groupdata != model.groupIndex):
            print("model in group " + model.group + " is not active")
            return None
        else:
            #get XY data from database
            modelDataX = []
            modelDataY = [] 
            for tag in model.analysis.tagNames:
                hbaseTagName = tag[0]
                lag = tag[1]
                isX = tag[2]
                print("hbaseTagName" + hbaseTagName + "(" + str(lag) + ")" + str(isX))
                if (isX):
                    modelDataX.append(0.0)
                else:
                    modelDataY.append(0.0)
            #test 2D x
            modelDataX1 = []
            modelDataX1.append(modelDataX.copy())
            modelDataX1.append(modelDataX.copy())
            modelDataX1.append(modelDataX.copy()) 
            modelDataX1 = np.array(modelDataX1)
            
            #preprocssing data for model
            modifiedModelDataX = ModifyData.modifyX(model.getAllModify(), model.analysis, modelDataX1)
            modifiedModelDataY = ModifyData.modifyY(model.getAllModify(), model.analysis, modelDataY)
            return (modifiedModelDataX, modifiedModelDataY)

        
    #model: ModelDataInit.ModelData
    @staticmethod
    def calculatePCA(model: ModelDataInit.ModelData, modifiedModelDataX: np.ndarray):   
        pca = model.analysis
        MSPCres = []#T2_value,T2_limit,SPE,SPE_limit,T2_Normal,SPE_normal,Fault_Value,T2_Contribution,SPE_Contribution
        calRes = PCAPrediction.caulculatePCAOnline(modifiedModelDataX, pca)
        t2limit = np.array([x*model.T2Scaling for x in pca.t2limit])
        spelimit = np.array([x*model.SPEScaling for x in pca.SPElimit])
        MSPCres.append(calRes.t2[0])
        MSPCres.append(t2limit)
        MSPCres.append(calRes.spe[0])
        MSPCres.append(spelimit)
        #t2Norm
        MSPCres.append(MSPCFaultDiagnosis.convertLimitToNomral(model.alarmLimit, calRes.t2[0],
            t2limit, True))
        #speNorm
        MSPCres.append(MSPCFaultDiagnosis.convertLimitToNomral(model.alarmLimit, calRes.spe[0],                                    
            spelimit, False))
        #mspcStatus
        MSPCres.append(MSPCFaultDiagnosis.calculateIfAbnormal(model.alarmType, model.alarmLimit, calRes.t2[0],
            calRes.spe[0], t2limit, spelimit))
        t2Contribution = ContributionCalculate.getT2ContributionPCA(modifiedModelDataX,
            calRes, pca)
        MSPCres.append(t2Contribution)
        speContribution = ContributionCalculate.getSPEXContributionPCA(
            modifiedModelDataX, calRes, pca)
        MSPCres.append(speContribution)
        return MSPCres

    @staticmethod
    def calculatePLS(model: ModelDataInit.ModelData, modifiedModelDataX: np.ndarray,
        modifiedModelDataY: np.ndarray, oriModelDataY: np.ndarray = None):
        hasY = True
        if (modifiedModelDataX == None or modifiedModelDataX.length == 0):
            raise PLSPredictionException("modified dataX is empty")
        else:
            if  (modifiedModelDataY == None or oriModelDataY == None or len(modifiedModelDataY) == 0
                or len(oriModelDataY) != len(modifiedModelDataY)):
                #raise PLSPrediction.PLSPredictionException("modified dataY is empty")
                hasY = False
        
        MSPCres = []
        #T2_value,T2_limit,SPE,SPE_limit,T2_Normal,SPE_normal,Fault_Value,T2_Contribution,SPE_Contribution
        #ResidualStatus,RsidualValue,ResidualLimit,Predictive,RealYValue, 
        
        pls = model.analysis.asInstanceOf[ModelDataInit.PLS]
        calRes = PLSPrediction.caulculatePLSOnline(modifiedModelDataX, modifiedModelDataY, pls)
        t2limit = np.array([x * model.T2Scaling for x in pls.t2limit])
        spelimit = np.array([x * model.SPEScaling for x in pls.SPElimit])
        MSPCres.append(calRes.t2[0])
        MSPCres.append(t2limit)
        MSPCres.append(calRes.spe[0])
        MSPCres.append(spelimit)
        #t2Norm
        MSPCres.append(MSPCFaultDiagnosis.convertLimitToNomral(model.alarmLimit, calRes.t2[0], t2limit, True))
        #speNorm
        MSPCres.append(MSPCFaultDiagnosis.convertLimitToNomral(model.alarmLimit, calRes.spe[0], spelimit, False))
        #mspcStatus
        MSPCres.append(MSPCFaultDiagnosis.calculateIfAbnormal(model.alarmType, model.alarmLimit, calRes.t2[0],
            calRes.spe[0], t2limit, spelimit))
        
        t2Contribution = ContributionCalculate.getT2ContributionPLS(modifiedModelDataX, calRes, pls)
        MSPCres.append(t2Contribution)
        speXContribution = ContributionCalculate.getSPEXContributionPLS(modifiedModelDataX, calRes, pls)
            
        MSPCres.append(speXContribution)
        obsY = None
        resY = None
        status = "" 
        resLimit = ""
        predY = obsY
        if (hasY):
            if (oriModelDataY != None and len(oriModelDataY) != 0):
                obsY = oriModelDataY
            else:
                obsY = ModifyData.inverseModifyY(model.getAllModify, model.analysis, modifiedModelDataY)            
            resY = predY - obsY
            plsstatusandlimit = MSPCFaultDiagnosis.calCulateStatus(resY, pls)
            status = plsstatusandlimit[0] 
            resLimit = plsstatusandlimit[1]
            MSPCres.append(status)#ResidualStatus
            MSPCres.append(arrayToString(resY, ","))#ResidualValue
            MSPCres.append(resLimit)#ResidualLimit
            #use the latest prediction
            MSPCres.append(arrayToString(predY, ","))#Predictive
            MSPCres.append(arrayToString(obsY, ","))#RealYValue
        return MSPCres
        
    @staticmethod
    def calculatePCAPLS(datax, datay, modelid, model, fillna = True):
        pcarescol = ['T2_value','T2_limit','SPE','SPE_limit','T2_Normal','SPE_Normal',\
            'MSPC_Status','T2_Contribution','SPE_Contribution']
        plsrescol = pcarescol + ['ResidualStatus','ResidualValue',\
            'ResidualLimit','Predictive,RealYValue']
        
        modifieddataX = ModifyData.modifyX(model.getAllModify(), model.analysis, datax)
        modifieddataY = ModifyData.modifyY(model.getAllModify(), model.analysis, datay)    
        if (modifieddataX is not None) :
            if (model.analysis.isPCA):
                if fillna:
                    modifieddataX[np.isnan(modifieddataX)] = 0 
                res = LatentGoModelLoading.calculatePCA(model, modifieddataX)
                df = pd.DataFrame([res + [0, modelid]]\
                    ,columns = pcarescol + ['ModelTypeID','ModelID']) 
                return df
            else:
                if (modifieddataY is None):
                    return None
                else:
                    if fillna:
                        modifieddataX[np.isnan(modifieddataX)] = 0 
                        modifieddataX[np.isnan(modifieddataY)] = 0 
                    res = LatentGoModelLoading.calculatePLS(model, modifieddataX, modifieddataY)
                    df = pd.DataFrame([res + [1, modelid]], columns = plsrescol + ['ModelTypeID','ModelID'])
                    return df 
        else:
            return None 
    
    #data: time by var 
    @staticmethod
    def predictARModel(data, xcount, lag, arpredpoints, logger):
        if len(data) <= lag:
            #TODO:maker Logger
            logger.warn("AR DATA IS NOT ENOUGH")
            return None
        def predict(clf, ardatax, timedelta, lastdata, arpredpoints):
            predres = clf.predict(ardatax)
            timestamp = list(ardatax.index)
            res = [lastdata]
            ctime = timestamp[-1]   
            futuredata = ardatax.iloc[-1,:].values
            try:
                for _ in range(arpredpoints):
                    futuredata[xcount:] = futuredata[:(len(futuredata)-xcount)]
                    futuredata[:xcount] = res[-1] 
                    res.append(clf.predict(futuredata.reshape(1,-1)))
                    ctime = ctime + timedelta
                    timestamp.append(ctime)
            except:
                logger.warn("SOME ERROR OCCUR IN AR MODEL PREDICTING")
            res = np.concatenate([predres, np.array(res[1:]).reshape(-1, xcount)],axis=0)    
            return pd.DataFrame(res ,columns = data.columns, index = pd.to_datetime(timestamp))
          
        clf = Ridge(alpha=1.0)
        lagdata = pd.concat([data.shift(i) for i in range(lag+1)],axis=1)
        ardatax = lagdata.iloc[lag:, xcount:]#[[data(t-fittpoint),data(t-fittpoint-1),...],[data(t-fittpoint-1),data(t-fittpoint-2),..],...,[data(t-1),data(t-2),...data(t-lag)]]'
        ardatay = lagdata.iloc[lag:, :xcount]#[[data(t-fittpoint+1)],...,[data(t)]]'
        
        #TODO check this
        ardatax = ardatax.fillna(0)
        ardatay = ardatay.fillna(0)
        clf.fit(ardatax, ardatay) 
        timedelta = data.index[1] - data.index[0]
        return predict(clf, ardatax, timedelta, ardatay.values[-1,:], arpredpoints)
        
            