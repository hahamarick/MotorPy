from ..MSPC import Logger
from . import HBaseSource
from . import SQLSource
from . import AlarmSend
import pandas as pd
import os
from ..MSPC.LatentGoModelLoading import LatentGoModelLoading
from ..MotorDiagnosisImpl.MSPCModel import MSPCModel
from ..MotorDiagnosisImpl.SPCModel import SPCModel

class MainFlow(object):
    def __init__(self, configure):
        self.configure = configure
        self.Logger = Logger.Logger.logger
        self.hbasesource = HBaseSource.HbaseSource(configure.hbase)
        self.sqlsource = SQLSource.SQLSource(configure.sql)
        self.alarmsend = AlarmSend.AlarmSend()
        HBaseSource.hbasesource = self.hbasesource
        SQLSource.sqlsource = self.sqlsource

    def getAllVectorTagsFromSQL(self):
        tags = ["TagName"]
        tablename = "tbl_Device_Tag"
        wherestatement =  "`DataType` = 'Vector'"
        taglists = self.sqlsource.getDataFromSQL(tags, tablename, wherestatement)
        return [tag[0] for tag in taglists]

    def __getMSPCModelsInfoFromSQL(self, hbasedatatags_vector):
        tags = ["ModelID", "ModelFileName", "UploadFileName", "T2Scale", "SPEScale", "SamplingTime", 'Vibration_MSPC', "Vibration_MSPC_Alarm"]
        tablename = self.configure.mspcmodels
        modelsiddata = self.sqlsource.getDataFromSQL(tags, tablename)

        # add Device Name into Sensordf
        SensorDeviceNamedf = self.sqlsource.getDataFrameFromSQL(["Sys_ID", "Caption"], "tbl_Device")
        SensorDeviceNamedf.rename({'Sys_ID': 'Device_Sys_ID'}, axis=1, inplace=True)

        models = []
        SQLModelResTagValues = []
        SQLModelResWhereStatements = []
        for m in modelsiddata:
            if m[tags.index("Vibration_MSPC")] != True or m[tags.index("Vibration_MSPC")] != 1:
                continue    # not loadding mpsc model information
            modelID = m[tags.index("ModelID")]
            # ModelFileName = self.configure.modelfolder + str(modelID) + ".lgm"
            ModelFileName = m[tags.index("UploadFileName")]
            SPEScale = m[tags.index("SPEScale")] if m[tags.index("SPEScale")] is not None else 1.5
            T2Scale = m[tags.index("T2Scale")] if m[tags.index("T2Scale")] is not None else 1.5
            SamplingTime = m[tags.index("SamplingTime")] if m[tags.index("SamplingTime")] is not None else 600   # unit: second
            State = 1
            SendAlarm = m[tags.index("Vibration_MSPC_Alarm")] if m[tags.index("Vibration_MSPC_Alarm")] is not None else True
            try:
                model = LatentGoModelLoading.initModel(ModelFileName,  modelID, SamplingTime, T2Scale, SPEScale, SendAlarm)
                model.SendAlarm = SendAlarm
                models.append(model)
            except:
                if not os.path.isfile(ModelFileName):
                    # print("{}.lgm IS NOT EXIT".format(modelID))
                    self.Logger.logger.warning("{}.lgm IS NOT EXIT".format(modelID))
                State = 0

            SQLresValuePairs = []
            SQLresValuePairs.append(("State", State))
            if State == 1:
                if model.analysis.columnsX is not None:
                    SQLresValuePairs.append(("VariableX",','.join(model.analysis.columnsX)))
                if model.analysis.columnsY is not None:
                    SQLresValuePairs.append(("VariableY",','.join(model.analysis.columnsY)))

            SQLModelResTagValues.append(SQLresValuePairs)
            SQLModelResWhereStatements.append("`ModelID` = %s" % str(modelID))
            #TODO test
            # break

        #update loaded MSPC model to SQL
        if SQLModelResTagValues != []:
            self.sqlsource.updateSQL(SQLModelResTagValues, SQLModelResWhereStatements, self.configure.mspcmodels)

        tags = ["Model_ID", "TagName", "Parameter_Name"]
        tablename = self.configure.mspcrestags
        hbaseoutputtags = self.sqlsource.getDataFromSQL(tags, tablename)
        hbaseoutputtagsdict = {}
        for (modelid, hbasetag, tag) in hbaseoutputtags:
            if not modelid in hbaseoutputtagsdict:
                hbaseoutputtagsdict[modelid] = {}
            hbaseoutputtagsdict[modelid][tag] = hbasetag
        hbaseoutputtagsdictkeys = hbaseoutputtagsdict.keys()
        for m in models:
            if m.id in hbaseoutputtagsdictkeys:
                m.hbaseoutputtags = hbaseoutputtagsdict[m.id]
        return [MSPCModel(m, self.configure, hbasedatatags_vector, self.hbasesource, SensorDeviceNamedf) for m in models]

    def __getSPCModelsInfoFromSQL(self, mspcmodels):
        tags = ["TagName", "Limit_AB", "Limit_BC", "Limit_CD", "Location", "Direction", "Device_Sys_ID", "Parameter_Name", "Vibration_SPC", "Vibration_Spectrum", "Vibration_SPC_Alarm", "Vibration_Spectrum_Alarm"]
        tablename = self.configure.spctagstable
        hhtlimitsdf = self.sqlsource.getDataFrameFromSQL(["Limit","Device_Sys_ID","Location","Direction","Freq"], self.configure.spcfreqlimittable)
        SensorHbaseOutputTagNamesdf = self.sqlsource.getDataFrameFromSQL(["TagName","Location","Direction","Device_Sys_ID","Parameter_Name"], self.configure.spcrestags)
        Sensordf = self.sqlsource.getDataFrameFromSQL(tags, tablename)
        Sensordf[['Limit_AB','Limit_BC','Limit_CD']] = Sensordf[['Limit_AB','Limit_BC','Limit_CD']].astype('float')#.apply(lambda x: np.array(x.values), axis=1)
        ## add Device Name into Sensordf
        SensorDeviceNamedf = self.sqlsource.getDataFrameFromSQL(["Sys_ID", "Caption"], "tbl_Device")
        SensorDeviceNamedf.rename({'Sys_ID': 'Device_Sys_ID'}, axis=1, inplace=True)
        Sensordf = pd.merge(Sensordf, SensorDeviceNamedf, on='Device_Sys_ID')
        spcmodels = [SPCModel(Sensordf, SensorHbaseOutputTagNamesdf, hhtlimitsdf, self.configure, mspcmodels, self.hbasesource)]#.arconfig, self.configure.spclimitcount, mspcmodels)]
        return spcmodels

    def loadingModels(self, hbasedatatags_vector):
        #get MSPC Model
        mspcmodels = self.__getMSPCModelsInfoFromSQL(hbasedatatags_vector)
        self.models = mspcmodels

        #get SPC Model
        spcmodels = self.__getSPCModelsInfoFromSQL(mspcmodels)
        self.models.extend(spcmodels)
        self.models = [m for m in self.models if m is not None]
        return self.models

    def getAllModelInputHbaseTags(self):
        tags = []
        for m in self.models:
            tags.extend(m.getInputHBaseTags())
        return list(set(tags))

    def getDataFromHbase(self, tags, timestamp):
        df = self.hbasesource.getDataFromHbase(tags, timestamp)
        return df

    def getRecentDataFromHbase(self, tags, timestamp, timeintervalmin):
        df = self.hbasesource.getRecentDataFromHbase(tags, timestamp, timeintervalmin)
        return df

    def predictionAllModels(self, hbase_current_data):
        if hbase_current_data.empty:
            return (None, None, None)

        hbseredfs = []
        sqldfs = []
        SPCLocationResdf = []
        calculatedtime = []
        for m in self.models:
            pred_reshbase, pred_ressql, pred_SPCLocationRes = m.predict(hbase_current_data)
            if pred_reshbase is not None and len(pred_reshbase) > 0:
                hbseredfs.append(pred_reshbase)
            if pred_ressql is not None and len(pred_ressql) > 0:
                sqldfs.append(pred_ressql)
            if pred_SPCLocationRes is not None and len(pred_SPCLocationRes) > 0:
                SPCLocationResdf.append(pred_SPCLocationRes)

            calculatedtime.append(m.getEvalationTime())

        #remove empty df or None df in sqlrespairs
        sqldfsfilter = []
        for df in sqldfs:
            if (df is not None and len(df) != 0):
                sqldfsfilter.append(df)

        return (sqldfsfilter, hbseredfs, calculatedtime, SPCLocationResdf)

    def writeToSQL(self, sqlresdfs, calculatedtime):
        #sqlresdfs is array of df
        #each df has multiple rows
        if sqlresdfs is not None and len(sqlresdfs) != 0:
            self.sqlsource.writeToSQLFromDataFrames(sqlresdfs, 'AlarmEvent')

    def writeToSQL_SPCLocationResdf(self, SPCLocationResdf, calculatedtime):
        if SPCLocationResdf is not None and len(SPCLocationResdf) != 0:
            df = SPCLocationResdf[0]
            whereStatementArray = ["TagName=\'%s\'" %segment for segment in df.columns.tolist()]
            self.sqlsource.updateToSQLFromDataFrame(df, whereStatementArray, calculatedtime, 'tbl_Vibration_SPC_Tag')

    def writeToHBase(self, hbseresdf, calculatedtime):
        #hbseresdf is array of df
        #each df has only row
        if hbseresdf is not None and len(hbseresdf) != 0:
            df = pd.concat(hbseresdf,axis=1).fillna('')
            self.hbasesource.writeToHbaseFromDataFrame(df)

    def sendToMail(self, sqlresdfs):
        if sqlresdfs is not None and len(sqlresdfs) != 0:
            self.alarmsend.mailEventRule_ID = self.configure.mailEventRule_ID
            self.alarmsend.url_mail = self.configure.url_mail
            self.alarmsend.UserID = 'admin'
            self.alarmsend.msgwritetosql(sqlresdfs)

    def sendToLine(self, sqlresdfs):
        if sqlresdfs is not None and len(sqlresdfs) != 0:
            self.alarmsend.msgsendtoline(sqlresdfs)