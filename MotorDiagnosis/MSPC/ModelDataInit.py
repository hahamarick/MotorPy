from .Util import getOrElse,getFullTagFromHbaseTag,getXMLChildsNodeAtrrib,mergeString,isEmpty\
    ,decondingAsArraystr,decondingAsArrayDouble,decondingAsInt,decondingAsbiArrayDouble,listToNumpy,convertToFreqIndexTagFullName
from typing import Dict, Tuple, List
import re
import numpy as np
from .Logger import Logger
from .BasicModify import BaseModify,ScaleFunctionType,TransformFunctionType
from .ModifyFactory import ScalingModifier,TransformModifier,LagformModifier
from xml.etree.ElementTree import Element
class ModelDataInit(object):
    logger = Logger.logger
    __lagPPattern = re.compile(r'(.+?)(\.L\d+)?$')
    #markXY True: X, False: Y 
    @staticmethod
    def getTagNamesAndLagList(columns: List[str], modelNameToTag: (str, Dict[str,str]),
        tmpLagMap: Dict[str, int],  isX = True):
        if columns is None:
            return None
        else:
            baseName = modelNameToTag[0]
            modelNameToTagMap = modelNameToTag[1]
            useModelTagNameAsHbaseTag = len(modelNameToTagMap) == 0 
            res = []     
            for c in columns:
                match = ModelDataInit.__lagPPattern.search(c)
                colName = match[1] 
                lag = match[2]        
                
                lagv = 0
                if not isEmpty(lag):
                    lagv = int(lag.strip().replace(".L","")) 
                hbaseTag = colName
                if (not useModelTagNameAsHbaseTag):
                    hbaseTag = getOrElse(modelNameToTagMap, colName, colName)
                hbaseTag = getFullTagFromHbaseTag(baseName, hbaseTag)                     
                if (tmpLagMap != None and lagv > getOrElse(tmpLagMap, colName, -1)):
                    tmpLagMap[hbaseTag] = lagv
                
                if isEmpty(hbaseTag):
                    ModelDataInit.logger.warn("model tag can't found corresponding data source tag %s %s " % (colName, "\nplease check setting.xml"))
                res.append((hbaseTag, lagv, isX))
            return res
        
    @staticmethod                          
    def __procXMLFile(nodes: Element, askedBaseTag: str) -> Dict[str, List[Element]]:
        node_map = None
        #for child_of_node in node:
        if nodes.tag == askedBaseTag:
            node_map = {}
            for node in nodes:
                if not node.tag in node_map:                    
                    node_map[node.tag] = [] 
                node_map[node.tag].append(node)
        return node_map

    @staticmethod   
    def getTagNamesWithoutLagList(columns: List[str],
        modelNameToTag: (str, Dict[str,str]),
        tmpLagMap: Dict[str, int]):
        return [convertToFreqIndexTagFullName((x[0],x[1],x[2])) for x in \
            ModelDataInit.getTagNamesAndLagList(columns, modelNameToTag, tmpLagMap) if not isEmpty(x[0])]

    class Modifier(object):
        def __init__(self, node: Element, modelNameToTag: Tuple[str,Dict[str,str]]):
            attrib = node.attrib
            self.mclass = attrib["Class"]
            self.name = attrib["Name"]
            
            attrib = getXMLChildsNodeAtrrib(node)

            if "Columns" in attrib:
                self.columns = decondingAsArraystr(attrib["Columns"].text)
            if "Averages" in attrib:
                self.averages = decondingAsArrayDouble(attrib["Averages"].text)
            if "StdDevs" in attrib:
                self.stdDevs = decondingAsArrayDouble(attrib["StdDevs"].text)
            self.coefficients = None
            if "Function" in attrib:
                if attrib["Function"] is not None:
                    self.coefficients = decondingAsArrayDouble(attrib["Function"].text)
                    if "IntType" in attrib["Function"].attrib:
                        self.functionType = decondingAsInt(attrib["Function"].attrib["IntType"])   
                        
            #averages and stdDevs are related to allColumns(which could have lag-label)
            self.allColumns = []
            if "AllColumns" in attrib:
                self.allColumns = decondingAsArraystr(attrib["AllColumns"].text)
                
            self.tagNames = ModelDataInit.getTagNamesWithoutLagList(self.columns, modelNameToTag, None)
            self.allTagNames = ModelDataInit.getTagNamesWithoutLagList(self.allColumns, modelNameToTag, None)

        #modifyMap: List[(str, List[BaseModify])]
        def getModify(self, modifyMap):
            if self.mclass == "ScalingModifier":
                m = ScalingModifier(self.name, self.tagNames, self.averages,\
                    self.stdDevs, self.allTagNames, ScaleFunctionType(self.functionType))
                if (modifyMap != None): modifyMap[0][1].append(m)
                return m
            elif self.mclass == "TransformModifier":
                m = TransformModifier(self.name, self.tagNames, self.coefficients, TransformFunctionType(self.functionType))
                if (modifyMap != None): modifyMap[1][1].append(m)
                return m
            elif self.mclass == "LagModifier":
                m = LagformModifier(self.name, self.tagNames)
                if (modifyMap != None): modifyMap[2][1].append(m)
                return m
            else:
                return BaseModify(self.name, self.columns)
            
    @staticmethod      
    def __AllModifier(nodes: List[Element],
        modelNameToTag: (str, Dict[str,str])):
        modifiers = []#List[Modifier]();
        for node in nodes:
            modifiers.append(ModelDataInit.Modifier(node, modelNameToTag))
        return  modifiers

    class Analysis(object):
        def __init__ (self, node: Element
            , modelNameToTag: (str, Dict[str,str])
            , tmpLagMap: Dict[str, int]
            , PCA: bool):
            if "Name" in node.attrib:
                self.name = node.attrib["Name"]
            attrib = getXMLChildsNodeAtrrib(node)
            self.columnsX:List[str] = None
            self.columnsY:List[str] = None
            if (PCA):
                if "Columns" in attrib:
                    self.columnsX = decondingAsArraystr(attrib["Columns"].text)
            else:        
                if "ColumnsX" in attrib:
                    self.columnsX = decondingAsArraystr(attrib["ColumnsX"].text)
                if "ColumnsY" in attrib:
                    self.columnsY = decondingAsArraystr(attrib["ColumnsY"].text)
    
            self.columns = mergeString(self.columnsX, self.columnsY);
            self.tagNamesX = ModelDataInit.getTagNamesAndLagList(self.columnsX, modelNameToTag, tmpLagMap, True) \
            if modelNameToTag != None else None
            self.tagNamesY = ModelDataInit.getTagNamesAndLagList(self.columnsY, modelNameToTag, tmpLagMap, False) \
            if modelNameToTag != None else None
            self.tagNames = mergeString(self.tagNamesX, self.tagNamesY);
            if "TitleName" in attrib:
                self.titleName = attrib["TitleName"].text
            self.isPCA = PCA
            self.isPLS = not PCA

    class PCA(Analysis):
        def __converttonumpyarray(self):
            self.loadings = listToNumpy(self.loadings)
            self.t2limit = listToNumpy(self.t2limit)
            self.SPElimit = listToNumpy(self.SPElimit)
            self.varT = listToNumpy(self.varT)
            self.rawDataAverage = listToNumpy(self.rawDataAverage)
            self.rawDataStdDev = listToNumpy(self.rawDataStdDev) 
            self.sumScores = listToNumpy(self.sumScores)
            self.r2xv = listToNumpy(self.r2xv)

        def __init__ (self, node: Element, pcaNodes: Element,
            modelNameToTag: (str, Dict[str,str]),
            tmpLagMap: Dict[str, int]):
            super(ModelDataInit.PCA, self).__init__(node, modelNameToTag, tmpLagMap, True)
            if "PCs" in pcaNodes.attrib:
                self.pcs = int(pcaNodes.attrib["PCs"])
            attrib = getXMLChildsNodeAtrrib(pcaNodes)
            self.loadings = None
            self.t2limit = None
            self.SPElimit = None
            self.varT = None
            self.rawDataAverage = None
            self.rawDataStdDev = None
            self.sumScores = None
            self.r2xv = None
            
            if "Loadings" in attrib:
                self.loadings = decondingAsbiArrayDouble(attrib["Loadings"].text)
            if "T2limit" in attrib:
                self.t2limit = decondingAsArrayDouble(attrib["T2limit"].text)
            if "SPElimit" in attrib:
                self.SPElimit = decondingAsArrayDouble(attrib["SPElimit"].text)
            if "varT" in attrib:
                self.varT = decondingAsArrayDouble(attrib["varT"].text)
            if "rawDataAverage" in attrib:
                self.rawDataAverage = decondingAsArrayDouble(attrib["rawDataAverage"].text)
            if "rawDataStdDev" in attrib:
                self.rawDataStdDev = decondingAsArrayDouble(attrib["rawDataStdDev"].text)
            if "sumScores" in attrib:
                self.sumScores = decondingAsArrayDouble(attrib["sumScores"].text)
            if "R2XV" in attrib:
                self.r2xv = decondingAsbiArrayDouble(attrib["R2XV"].text)
            self.__converttonumpyarray()
            
    class PLS(Analysis):
        def __converttonumpyarray(self):
            self.loadings = listToNumpy(self.loadings)
            self.w = listToNumpy(self.w)
            self.xLoadings = listToNumpy(self.xLoadings)
            self.yloadings = listToNumpy(self.yloadings)
            self.t2limit = listToNumpy(self.t2limit)
            self.SPElimit = listToNumpy(self.SPElimit)
            self.varT = listToNumpy(self.varT)
            self.rawDataAverage = listToNumpy(self.rawDataAverage)
            self.rawDataStdDev = listToNumpy(self.rawDataStdDev) 
            self.sumScores = listToNumpy(self.sumScores)
            self.r2xv = listToNumpy(self.r2xv)
            self.RESYStdAndMean = listToNumpy(self.RESYStdAndMean)

        
        def __init__ (self, node: Element, plsNodes: Element,
            modelNameToTag: (str, Dict[str,str]),
            tmpLagMap: Dict[str, int]):
            super(ModelDataInit.PLS, self).__init__(node, modelNameToTag, tmpLagMap, False)
            if "PCs" in plsNodes.attrib:
                self.pcs = int(plsNodes.attrib["PCs"])
            attrib = getXMLChildsNodeAtrrib(plsNodes) 
            
            self.loadings = None
            self.w = None
            self.xLoadings = None
            self.yloadings = None
            self.t2limit = None
            self.SPElimit = None
            self.varT = None
            self.rawDataAverage = None
            self.rawDataStdDev = None
            self.sumScores = None
            self.r2xv = None
            self.RESYStdAndMean = None
        
            if "R" in plsNodes.attrib:
                self.loadings = decondingAsbiArrayDouble(attrib["R"].text)
            if "W" in plsNodes.attrib:
                self.w = decondingAsbiArrayDouble(attrib["W"].text)
            if "XLoadings" in plsNodes.attrib:
                self.xLoadings = decondingAsbiArrayDouble(attrib["XLoadings"].text)
            if "YLoadings" in plsNodes.attrib:
                self.yloadings = decondingAsbiArrayDouble(attrib["YLoadings"].text)
            if "T2limit" in plsNodes.attrib:
                self.t2limit = decondingAsArrayDouble(attrib["T2limit"].text)
            if "SPElimit" in plsNodes.attrib:                
                self.SPElimit = decondingAsArrayDouble(attrib["SPElimit"].text)
            if "varT" in plsNodes.attrib:
                self.varT = decondingAsArrayDouble(attrib["varT"].text)
            if "rawDataAverage" in plsNodes.attrib:
                self.rawDataAverage = decondingAsArrayDouble(attrib["rawDataAverage"].text)
            if "rawDataStdDev" in plsNodes.attrib:
                self.rawDataStdDev = decondingAsArrayDouble(attrib["rawDataStdDev"].text)
            if "sumScores" in plsNodes.attrib:
                self.sumScores = decondingAsArrayDouble(attrib["sumScores"].text)
            if "R2VX" in plsNodes.attrib:
                self.r2xv = decondingAsbiArrayDouble(attrib["R2VX"].text)
            if "RESYStdAndMean" in plsNodes.attrib:
                self.RESYStdAndMean = decondingAsbiArrayDouble(attrib["RESYStdAndMean"].text)
            self.__converttonumpyarray()
            

    @staticmethod      
    def __AllAnalysis(nodes: List[Element], modelNameToTag: (str, Dict[str,str]), tmpLagMap: Dict[str, int]):
        res = []
        for node in nodes:
            attrib = getXMLChildsNodeAtrrib(node)
            if  "PCA" in attrib:
                pcaNodes = attrib["PCA"]
            elif "PLS" in attrib:
                plsNodes = attrib["PLS"]
            if (len(pcaNodes) > 0):
                res.append(ModelDataInit.PCA(node, pcaNodes, modelNameToTag, tmpLagMap))
            else:
                res.append(ModelDataInit.PLS(node, plsNodes, modelNameToTag, tmpLagMap))
        return res

    class ModelData(object):
        #modify: List[ModelDataInit.Modifier]
        #analysis: ModelDataInit.Analysis
        def __init__(self,
            modify, analysis,
            name: str, idi: str, alarmType: str, alarmLimit: str,
            modelDescript: str, bound: Tuple[np.double,np.double],
            factoryName: str, plantName: str, areaName: str,
            graphId: str, comment: str, alarmCond: str, normCond: str,
            T2Scaling: np.double, SPEScaling: np.double,
            modelNameToTag: (str, Dict[str,str]),
            dtwreftable,
            tagwithoutunfolding: List[str],
            initcolumns: List[str],
            xcolumns: List[str],
            group: str,
            samplingTime: int,
            groupIndex: int,
            groupTag: str):
        
            self.modify = modify
            self.analysis = analysis
            self.name = name
            self.id = idi
            self.alarmType = alarmType
            self.alarmLimit = alarmLimit
            self.modelDescript = modelDescript
            self.bound = bound
            self.name = name
            self.factoryName = factoryName
            self.plantName = plantName
            self.areaName = areaName
            self.graphId = graphId
            self.comment = comment
            self.alarmCond = alarmCond
            self.normCond = normCond
            self.T2Scaling = T2Scaling
            self.SPEScaling = SPEScaling
            self.modelNameToTag = modelNameToTag
            self.dtwreftable = dtwreftable
            self.tagwithoutunfolding = tagwithoutunfolding
            self.initcolumns = initcolumns
            self.xcolumns = xcolumns
            self.group = group
            self.samplingTime = samplingTime
            self.groupIndex = groupIndex
            self.groupTag = groupTag
            
        def getAllModify(self):
            modifyMap = [["ScalingModifier",[]], ["TransformModifier",[]], ["LagModifier",[]]]
            for m in self.modify:
                m.getModify(modifyMap)
            return {v[0]: v[1] for v in modifyMap}    

    
    @staticmethod     
    def generateModel(modelXML: Element,
        name: str, idi: str, alarmType: str, alarmLimit: str,
        modelDescript: str, bound: Tuple[np.double,np.double],
        factoryName: str, plantName: str, areaNam: str,
        graphId: str, comment: str, alarmCond: str, normCond: str,
        T2Scaling: np.double, SPEScaling: np.double, group: str, samplingTime: int,
        groupIndex: int, modelNameToTagi: Tuple[str, Dict[str, str]],
        tmpLagMapi: Dict[str, int]):
        
        mapdata: Dict[str,List[Element]] = ModelDataInit.__procXMLFile(modelXML, "Model")  
    
        modifier: List[Modifier] = None
        analysis: Analysis = None
        modelNameToTag = modelNameToTagi
        for data in mapdata.items():
            if data[0] == "Modifier":
                modifier = ModelDataInit.__AllModifier(data[1], modelNameToTag)
            elif data[0] == "Analysis":
                allana = ModelDataInit.__AllAnalysis(data[1], modelNameToTag, tmpLagMapi)
                if (allana != None and len(allana) > 0):
                    analysis = allana[0]
    
        #HbaseTag format: baseName + tag name in Model
        hbasebasename = modelNameToTag[0]
        if modelNameToTagi[1] is None or len(modelNameToTagi[1]) == 0:
            modelNameToTag = (hbasebasename, {tag: getFullTagFromHbaseTag(hbasebasename, tag) for tag in analysis.columns})

        #add group tag to model
        groupTag: str = None
        if group is not None:
            groupTag = getFullTagFromHbaseTag(hbasebasename, group)
            tmpLagMapi[groupTag] = 0
    
        model = ModelDataInit.ModelData(modifier, analysis, name, idi, alarmType, alarmLimit, modelDescript,
            bound, factoryName, plantName, areaNam, graphId, comment, alarmCond, normCond, T2Scaling,
            SPEScaling, modelNameToTag, None, None, None,None, group, samplingTime, groupIndex, groupTag)
        return model

    #if there is no conversion between hbasetag and model tag here (use empty Map)
    #as (hbaseBaseName, scala.collection.immutable.Map[str, str]())
    @staticmethod     
    def InitModel(modelXML: Element,
        fileName: str, idi: str, alarmType: str, alarmLimit: str,
        modelDescript: str, bound: Tuple[np.double,np.double],
        factoryName: str, plantName: str, areaNam: str,
        graphId: str, comment: str, alarmCond: str, normCond: str,
        T2Scaling: np.double, SPEScaling: np.double, group: str, samplingTime: int,
        groupIndex: int, modelNameToTagi: (str, Dict[str, str]),
        tmpLagMapi: Dict[str, int]):# -> ModelDataInit.ModelData:

    #if (APISecurity.VerificationFromKey() == False):
    #  return None
    #else:
        return ModelDataInit.generateModel(modelXML, fileName, idi, alarmType, alarmLimit, modelDescript, 
            bound, factoryName, plantName, areaNam, graphId, comment, 
            alarmCond, normCond, T2Scaling, SPEScaling, group, samplingTime, groupIndex,
            modelNameToTagi, tmpLagMapi) 