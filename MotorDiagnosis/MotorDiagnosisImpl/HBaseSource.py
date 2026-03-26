import sys
from thrift.transport.TSocket import TSocket
from thrift.transport.TTransport import TBufferedTransport
#from thrift.protocol import TBinaryProtocol
from ..Hbased.hbase.ttypes import *
from ..Hbased.hbase import Hbase
from ..MSPC import Logger
from ..MSPC.Util import convertHbaseTimePostfix, appendHbaseTimeToTag, splitHbaseTagAsTagAndTime, \
    dropHbaseTimeFromRowKey, calculateTimeStampFromTimeAndInterval
from ..MotorDiagnosisImpl.Util import Util
from typing import List
import pandas as pd
import numpy as np
class HbaseSource(object): 
    hbasesource = None    
    def disconnect(self):
        if self.client != None:
            del self.client 
        self.client = None

    def connect(self):
        if self.client != None:
            return
        try:
            transport = TBufferedTransport(TSocket(self.host, self.port))
            transport.open()
            protocol = TBinaryProtocol.TBinaryProtocol(transport)
            self.client = Hbase.Client(protocol)
        except:
            self.client = None
            self.logger.error("connect to hbase thrift error:" + str(sys.exc_info()[0]))          

    def initial(self, host, port, tablename, tableoutputname, cfname, columnname):
        self.logger = Logger.Logger.logger.logger
        self.host = host
        self.port = port
        self.tablename = tablename
        self.cfname = cfname
        self.columnname = columnname
        self.columnnameCF = cfname + ":" + columnname
        self.tableoutputname = tableoutputname
        self.client = None
        self.connect()
            
    def __init__(self, hbaseconfig):
        return self.initial(hbaseconfig['host'],hbaseconfig['port'],hbaseconfig['tablename'],
                            hbaseconfig['tableoutputname'], hbaseconfig['cfname'],hbaseconfig['columnname'])
        
    def listAllTable(self):
        self.connect()
        if self.client == None:
            self.logger.warn("connect to hbase dose not succeed")
            return []
        tables = []
        try:
            tables = self.client.getTableNames()
        except:
            self.logger.error("listAllTable error:" + str(sys.exc_info()[0]))
            tables = []
        for table in tables:
            self.logger.debug(table)
        self.disconnect()
        return tables

    #datetime.datetime(2019, 1, 11, 19, 00)
    def getDataFromHbase(self, rowKeys, timestamp):
        self.connect()
        if self.client == None:
            self.logger.warn("connect to hbase dose not succeed")
            return None
        if not isinstance(timestamp,str):
            timestamp = convertHbaseTimePostfix(timestamp)                                   
        #rowkeys = ['GTECH.9021.A1.H.Auto_Spectrum-20190101190000','GTECH.9021.A1.H.Auto_Spectrum-20190101140000']
        if not isinstance(rowKeys,List):
            rowKeys = [rowKeys]
        rowKeys = [appendHbaseTimeToTag(key, timestamp) for key in rowKeys]
        result = self.client.getRowsWithColumns(self.tablename,rowKeys,[self.columnnameCF],None)
        colval = {}       
        for item in result:
            colval[dropHbaseTimeFromRowKey(item.row)] = [item.columns.get(self.columnnameCF).value]
        res = pd.DataFrame.from_dict(colval)
        if len(res) > 0:
            res.index = pd.to_datetime([timestamp])
        self.disconnect()
        return res

    def _getRageDataFromHbase(self, rowKeys, timestamp, timeintervalmin, samples=100):
        self.connect()
        if self.client == None:
            self.logger.warn("connect to hbase dose not succeed")
            return []
        if not isinstance(timestamp,str):
            timestamp = convertHbaseTimePostfix(timestamp)
        starttimestamp = calculateTimeStampFromTimeAndInterval(timestamp,-timeintervalmin * 60)
        endtimestamp = calculateTimeStampFromTimeAndInterval(timestamp, 60)
        if not isinstance(rowKeys,List):
            rowKeys = [rowKeys]
        rowKeys = [(appendHbaseTimeToTag(key, starttimestamp),appendHbaseTimeToTag(key, endtimestamp)) for key in rowKeys]
        allRowResult = []
        for (srowt,erowt) in rowKeys:
            scanNoSortColumns = TScan(startRow=srowt, stopRow=erowt, columns = [self.columnnameCF])
            ids = self.client.scannerOpenWithScan(self.tablename, scanNoSortColumns, None)
            rowResult = self.client.scannerGetList(ids, samples)
            self.client.scannerClose(ids)
            allRowResult.append(rowResult)
        self.disconnect()
        return allRowResult
    
    def getRecentDataFromHbase(self, rowKeys, timestamp, timeintervalmin):
        allRowResult = self._getRageDataFromHbase(rowKeys, timestamp, timeintervalmin) 
        colval = {}
        for rowResult in allRowResult:
            datatime = None
            if len(rowResult)>0:
                r = rowResult[-1]
                (tag, time) = splitHbaseTagAsTagAndTime(r.row)
                if datatime is None:
                    datetime = time
                elif (time > datetime):
                    time = datetime 
                colval[tag] = [r.columns.get(self.columnnameCF).value]
        res = pd.DataFrame.from_dict(colval)
        if len(res) > 0:
            res.index = pd.to_datetime([timestamp])
        return res

    def getRangeDataFromHbase(self, rowKeys, timestamp, timeintervalmin, samples):
        allRowResult = self._getRageDataFromHbase(rowKeys, timestamp, timeintervalmin * samples, samples)
        colval = {}
        timestamps = []

        # add count control
        count = samples
        for rindex, rowResult in enumerate(allRowResult):
            if (len(rowResult) < count):
                count = len(rowResult)
            # print(rindex, count)

        if count == 0:
            # print("getRangeDataFromHbase Failure!, DataLen=0")
            return None

        for rindex,rowResult in enumerate(allRowResult):
            res = []
            tag = None
            # if (len(rowResult) < count):
            #     count = len(rowResult)
            for i in range(count,0,-1):
                r = rowResult[-i]
                (tag, time) = splitHbaseTagAsTagAndTime(r.row)
                if rindex == 0:
                    timestamps.append(time)
                res.append(r.columns.get(self.columnnameCF).value)
            if tag is not None:
                colval[tag] = res
        res = pd.DataFrame.from_dict(colval)
        count = len(res)
        if len(res) > 0:
            res.index = pd.to_datetime(timestamps)
        return res

    #time fomrat: 20190101190000
    def writeToHbase(self, tagValuePairsi, userSpecifyTime = None):
        mutationsbatch = []
        (rowkeyValuePair, currentTimeString) = Util.makeRowKeyValuePair(tagValuePairsi,
            userSpecifyTime)
        self.connect()
        if self.client == None:
            self.logger.warn("connect to hbase dose not succeed")          
            return currentTimeString 

        for keyValue in rowkeyValuePair:
            mutations = [Hbase.Mutation(column=self.columnnameCF, value=keyValue[1])]
            mutationsbatch.append(Hbase.BatchMutation(row=keyValue[0],mutations=mutations))
        try:
            self.client.mutateRows(self.tablename, mutationsbatch, None)
        except:
            self.logger.error("write to hbase error:" + str(str(sys.exc_info()[0])))
        self.disconnect()
        return currentTimeString

    def writeToHbaseFromDataFrame(self, df):
        timestamp = convertHbaseTimePostfix(df.index[-1])
        values = df.values[-1]
        hbasevalues = []
        columns = df.columns
        for c,v in zip(columns,values):
            if isinstance(v, np.ndarray):                
                hbasevalues.append((c,Util.convert1DNumpyToStr(v.reshape(-1))))
            else: 
                hbasevalues.append((c,str(v)))
        return self.writeToHbase(hbasevalues, timestamp)