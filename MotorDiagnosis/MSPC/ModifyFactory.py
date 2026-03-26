from typing import List
from typing import Dict
import re
from .Util import eps,np,TagType,convertToFreqIndexTagFullName
from .BasicModify import ScaleFunctionType, TransformFunctionType, BaseModify
from ..MSPC import Logger
class ScalingModifier(BaseModify):
    def __init__(self, name: str, columns: List[str],  averages: List[np.double], \
        stdDevs: List[np.double],  allColumns: List[str],  functionType: ScaleFunctionType):
        super(ScalingModifier, self).__init__(name, columns)
        self.averages = averages
        self.stdDevs = stdDevs
        self.functionType = functionType

    def __scaleFunctionModify(self):
        #(v:np.double,std:np.double,avg:np.double)
        if self.functionType == ScaleFunctionType.UV:     
            return lambda v,std,avg: (v-avg)/(std+eps)
        elif self.functionType == ScaleFunctionType.MEANCENTER:
            return lambda v,std, avg: (v-avg)
        else:
            return lambda v,std, avg: v

    def __scaleFunctionInverseModify(self): 
        #(v:np.double,std:np.double,avg:np.double)
        if self.functionType == ScaleFunctionType.UV:     
            return lambda v,std,avg: v*(std+eps)+avg
        elif self.functionType == ScaleFunctionType.MEANCENTER:
            return lambda v,std,avg: v+avg
        else:
            return lambda v,std,avg: v

    def __findIndex(self, colName: str):
        return super(ScalingModifier, self).findIndexBsae(colName)

    def __findAllIndices(self, colNames: List[str]):
        return [self.__findIndex(colName) for colName in colNames]
  
    def __modifyAndInverseModifyImpl(self, colName: str, value: np.double, scaleFunction) -> np.double:
        index = self.__findIndex(colName)
        if (index != -1 and (not np.isnan(value))):
            return scaleFunction(value, self.stdDevs(index), self.averages(index))
        else:
            return value

    def __modifyAndInverseModifyImplArray(self, colNames: List[str], values: List[List[np.double]], scaleFunction) -> List[List[np.double]]:
        if (len(values) == 0 or len(values[0]) != len(colNames)):
            return None
        else :
            indices = self.__findAllIndices(colNames)
            res = []
            for value in values:
                r = []     
                for (vindex, index) in enumerate(indices):
                    if (index != -1 and (not np.isnan(value[vindex]))):
                        r.append(scaleFunction(value[vindex], self.stdDevs[index], self.averages[index]))
                    else:
                        r.append(value[vindex])
                res.append(r)           
        return res

    #values: 2d array 
    def __modifyAndInverseModifyImplNumpy(self, colNames: List[str], values:
        np.array, scaleFunction) -> np.array:
        if (len(values) == 0 or values.shape[1] != len(colNames)):
            return None
        else :
            res = values.copy()
            indices = self.__findAllIndices(colNames)
            for (vindex, index) in enumerate(indices):
                if index != -1:
                    res[:,vindex] = scaleFunction(res[:,vindex], self.stdDevs[index], self.averages[index])
        return res

    def Modify(self, colName: str, value: np.double):
        return self.__modifyAndInverseModifyImpl(colName, value, self.__scaleFunctionModify())

    def ModifyArray(self, colNames: List[str], values: List[List[np.double]]) -> List[List[np.double]]:
        if (isinstance(values, np.ndarray)):
            return self.__modifyAndInverseModifyImplNumpy(colNames, values, self.__scaleFunctionModify())
        else:
            return self.__modifyAndInverseModifyImplArray(colNames, values, self.__scaleFunctionModify())

    #def ModifyArrayNumpy(self, colNames: List[str], values: np.array):
    #    return self.__modifyAndInverseModifyImplNumpy(colNames, values, self.__scaleFunctionModify())

    def InverseModify(self, colName: str, value: np.double) -> np.double:
        return self.__modifyAndInverseModifyImpl(colName, value, self.__scaleFunctionInverseModify())

    def InverseModifyArray(self, colNames: List[str], values: List[List[np.double]]) -> List[List[np.double]]:
        if (isinstance(values, np.ndarray)):
            return self.__modifyAndInverseModifyImplNumpy(colNames, values, self.__scaleFunctionInverseModify())
        else:
            return self.__modifyAndInverseModifyImplArray(colNames, values, self.__scaleFunctionInverseModify())

    #def InverseModifyNumpy(self, colNames: List[str], values: np.array):
    #    return self.__modifyAndInverseModifyImplNumpy(colNames, values, self.__scaleFunctionInverseModify())


class TransformModifier(BaseModify):
    def __init__(self, name: str, columns: List[str], coefficients:
        List[np.double], functionType:TransformFunctionType):
        super(TransformModifier, self).__init__(name, columns)
        self.coefficients = coefficients
        self.functionType = functionType
        #self.__lagPattern = """(.+?)(.\d+)?(\.L\d+)?$"""r;
        self.__lagPPattern = re.compile(r'(.+?)(.\d+)?(\.L\d+)?$')
        
    #(v:np.double,coefficients:List[np.double])-    
    def __transformFunctionModify(self):
        if (self.coefficients is None):
            return lambda v, coefficients: v
        else :
            if self.functionType == TransformFunctionType.LINEAR:     
                return lambda v,coefficients: coefficients[0] * v + coefficients[1]
            elif self.functionType == TransformFunctionType.LOG:
                return lambda v,coefficients: np.log10(coefficients[0] * v + coefficients[1])
            elif self.functionType == TransformFunctionType.NEGLOG:
                return lambda v,coefficients: np.log10(coefficients[0] * v + coefficients[1])*(-1)
            elif self.functionType == TransformFunctionType.EXPONENTIAL:
                return lambda v,coefficients: np.exp(coefficients[0] * v + coefficients[1])
            elif self.functionType == TransformFunctionType.POWER:
                return lambda v,coefficients: np.power(coefficients[0] * v + coefficients[1], coefficients[2])
            elif self.functionType == TransformFunctionType.LOGIT:
                return lambda v,coefficients: np.log10(v-coefficients[0]) if (coefficients[1]-v) == 0 else \
                    np.log10((v-coefficients[0]) / (coefficients[1]-v))
            else:
                return lambda v,coefficients: v

    def __transformFunctionInverseModify(self):
        if (self.coefficients is None):
            return lambda v,coefficients: v
        else :
            if self.functionType == TransformFunctionType.LINEAR:     
                return lambda v,coefficients: \
                    (v - coefficients[1]) / coefficients[0] if coefficients[0] == 0 else \
                    (v - coefficients[1]) / coefficients[0]      
            elif self.functionType == TransformFunctionType.LOG:
                return lambda v,coefficients: \
                    np.power(10,v) - coefficients[1] if coefficients[0] == 0 else \
                    (np.power(10,v) - coefficients[1]) / coefficients[0]      
            elif self.functionType == TransformFunctionType.NEGLOG:
                return lambda v,coefficients: \
                    np.power(10,-v) - coefficients[1] if coefficients[0] == 0 else \
                    (np.power(10,-v) - coefficients[1]) / coefficients[0]        
            elif self.functionType == TransformFunctionType.EXPONENTIAL:
                return lambda v,coefficients: \
                    np.log(v) - coefficients[1] if coefficients[0] == 0 else \
                    (np.log(v) - coefficients[1]) / coefficients[0]
            elif self.functionType == TransformFunctionType.POWER:
                return lambda v,coefficients: \
                    np.power(v, 1.0 / coefficients[2]) - coefficients[1] if coefficients[0] == 0 else \
                    (np.power(v, 1.0 / coefficients[2]) - coefficients[1]) / coefficients[0]
            elif self.functionType == TransformFunctionType.LOGIT:
                return lambda v,coefficients: \
                    coefficients[1] * np.exp(v) + coefficients[0] if (1-np.exp(v)) == 0 else \
                    (coefficients[1] * np.exp(v) + coefficients[0]) / (1-np.exp(v))
            else:
                return lambda v,coefficients: v
        
  
    def __findIndex(self, colName: str):
        if (colName is None):
            return -1
        else :
            match = self.__lagPPattern.search(colName)
            colNameb = match[1] 
            #freqIndexS = match[2] 
            #lag = match[3]            
            #self.lagPattern(colNameb, freqIndexS, lag) = colName
            if (colNameb is None):
                return -1
            else:
                return super(TransformModifier, self).findIndexBsae(colNameb)
    
    def __findAllIndices(self, colNames: List[str]):
        return [self.__findIndex(colName) for colName in colNames]

    def __modifyAndInverseModifyImpl(self, colName: str, value: np.double,
        transformFunction) -> np.double:
        index = self.__findIndex(colName)
        if index != -1 and (not np.isnan(value)):
            return transformFunction(value, self.coefficients)
        else:
            return value 

    #def __modifyAndInverseModifyImplArray(self, colNames: List[str], values:
    #    List[List[np.double]], transformFunction) -> List[List[np.double]]:
    #    if len(values) == 0 or len(values[0]) != len(colNames):
    #        return None
    #    else:
    #        return [self.__modifyAndInverseModifyImpl(c, v, transformFunction) for value in values for (c,v) in zip(self.columns, value)]

    def __modifyAndInverseModifyImplArray(self, colNames: List[str], values:
        List[List[np.double]], transformFunction) -> List[List[np.double]]:
        if (len(values) == 0 or len(values[0]) != len(colNames)):
            return None
        else :
            indices = self.__findAllIndices(colNames).zipWithIndex
            res = []
            for value in values:
                r = []     
                for (vindex, index) in enumerate(indices):
                    if (index != -1 and (not np.isnan(value[vindex]))):
                        r.append(transformFunction(value[vindex], self.coefficients))
                    else:
                        r.append(value[vindex])
                res.append(r)           
        return res


    #values: 2d array 
    def __modifyAndInverseModifyImplNumpy(self, colNames: List[str], values:
        np.array, transformFunction) -> np.array:
        if (len(values) == 0 or values.shape[1] != len(colNames)):
            return None
        else :
            res = values.copy()
            indices = self.__findAllIndices(colNames).zipWithIndex
            vindices = [vindex for (vindex, index) in enumerate(indices) if index != -1]
            res[:,vindices] = transformFunction(res[:,vindices], self.coefficients)
        return res


    def Modify(self, colName: str, value: np.double):
        self.__modifyAndInverseModifyImpl(colName, value, self.__transformFunctionModify())
  
    def ModifyArray(self, colNames: List[str], values: List[List[np.double]]) -> List[List[np.double]]:
        if (isinstance(values, np.ndarray)):
            self.__modifyAndInverseModifyImplNumpy(colNames, values, self.__transformFunctionModify())
        else:
            self.__modifyAndInverseModifyImplArray(colNames, values, self.__transformFunctionModify())

    #def ModifyArrayNumpy(self, colNames: List[str], values: np.array):
    #    self.__modifyAndInverseModifyImplArray(colNames, values, self.__transformFunctionModify())

    def InverseModify(self, colName: str, value: np.double) -> np.double:
        self.__modifyAndInverseModifyImpl(colName, value, self.__transformFunctionInverseModify())
  
    def InverseModifyArray(self, colNames: List[str], values: List[List[np.double]]) -> List[List[np.double]]:
        if (isinstance(values, np.ndarray)):
            self.__modifyAndInverseModifyImplNumpy(colNames, values, self.__transformFunctionModify())
        else:
            self.__modifyAndInverseModifyImplArray(colNames, values, self.__transformFunctionInverseModify())

    #def InverseModifyArrayNumpy(self, colNames: List[str], values: np.array):
    #    self.__modifyAndInverseModifyImplNumpy(colNames, values, self.__transformFunctionInverseModify())


class LagformModifier(BaseModify):
    def __init__(self, name: str, columns: List[str]):
        super(LagformModifier, self).__init__(name, columns)
         
class ModifyData(object):   
    #func: type modifyFunc = Function3[BaseModify, List[str], List[List[np.double]],List[List[np.double]]]
    #modify: scala.collection.immutable.Map[str,List[BaseModify]
    #tagNames:List[Util.tagType]
    @staticmethod
    def modifyImpl(modify, tagNames, data: List[List[np.double]], func) -> List[List[np.double]]:
        modelData = None
        if (modify is None or data is None):
            return data
        elif (data is None or tagNames is None):     
            return None
        else:
            modelData = data
            list2d = False;
            collen = len(data)
            if (isinstance(data[0],List)):
                collen = len(data[0])
                list2d = True
            elif (isinstance(data, np.ndarray)):
                collen = data.shape[1]
                list2d = True
            if (collen != len(tagNames)):
                Logger.Logger.logger.logger.warn("size is not id for modifying or inversemodifying")
                modelData = None
            else:
                modifyTypes = ["TransformModifier", "LagModifier", "ScalingModifier"]
                modiftypeinstance = []
                for modifyType in modifyTypes:
                    if modifyType in modify:
                        modiftypeinstance.extend(modify[modifyType])
                
                fulltagnams = [convertToFreqIndexTagFullName(tagName) for tagName in tagNames]
                for m in modiftypeinstance:
                    if list2d:
                        modelData = func(m, fulltagnams, modelData)
                    else:
                        modelData = func(m, fulltagnams, [modelData])[0]
        return modelData
    
    @staticmethod
    def modifyData(modify: Dict[str,List[BaseModify]],
        tagNames: List[TagType], data: List[List[np.double]]) -> List[List[np.double]]:
        func = lambda x,t,d: x.ModifyArray(t,d)
        return ModifyData.modifyImpl(modify, tagNames,data, func)
    
    @staticmethod
    #ana: ModelDataInit.Analysis
    def modifyAll(modify: Dict[str,List[BaseModify]],
        ana,  data: List[List[np.double]]) -> List[List[np.double]]:
        return ModifyData.modifyData(modify, ana.tagNames, data)
    
    @staticmethod
    def modifyX(modify: Dict[str,List[BaseModify]],
        ana, data: List[List[np.double]]) -> List[List[np.double]]:
        return ModifyData.modifyData(modify, ana.tagNamesX, data)
    
    @staticmethod
    def modifyY(modify: Dict[str,List[BaseModify]],
        ana, data: List[List[np.double]]) -> List[List[np.double]]:
        return ModifyData.modifyData(modify, ana.tagNamesY, data)
  
    @staticmethod  
    def inverseModifyData(modify: Dict[str,List[BaseModify]],
        tagNames: List[TagType], data:List[List[np.double]]) -> List[List[np.double]]:
        if data  is None:
            return None  
        func = lambda x,t,d: x.InverseModifyArray(t,d)
        return ModifyData.modifyImpl(modify,tagNames,data,func)

    @staticmethod
    def inverseModifyAll(modify: Dict[str,List[BaseModify]],
        ana, data: List[List[np.double]]) -> List[List[np.double]]:
        ModifyData.inverseModifyData(modify, ana.tagNames, data)

    @staticmethod
    def inverseModifyX(modify: Dict[str,List[BaseModify]],
        ana, data: List[List[np.double]]) -> List[List[np.double]]:
        return ModifyData.inverseModifyData(modify, ana.tagNamesX, data)

    @staticmethod
    def inverseModifyY(modify: Dict[str,List[BaseModify]],
        ana, data: List[List[np.double]]) -> List[List[np.double]]:
        return ModifyData.inverseModifyData(modify, ana.tagNamesY, data)
  

