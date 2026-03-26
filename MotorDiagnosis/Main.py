import sys
import os
sys.path.append(os.getcwd().replace('\\MotorDiagnosis', ''))

from MotorDiagnosis.MSPC import Logger
from MotorDiagnosis.MotorDiagnosisImpl.MainFlow import MainFlow
from MotorDiagnosis.MotorDiagnosisImpl.Configure import Configure 
from MotorDiagnosis.MSPC.Util import splitHbaseVector
import time
import datetime
import pandas as pd
import numpy as np

## initialization
config = Configure(xmlFileName=r'config_vm_toufen.xml')
diagnosisflow = MainFlow(config)
hbasedatatags_vector = diagnosisflow.getAllVectorTagsFromSQL()
diagnosisflow.loadingModels(hbasedatatags_vector)
hbasedatatags = diagnosisflow.getAllModelInputHbaseTags()
hbasedatatags_vector = list(set.intersection(set(hbasedatatags_vector),set(hbasedatatags)))
t_delta = datetime.timedelta(minutes=int(config.samplingTimeMin))

TestFlag = True if config.TestFlag == 1 else False
if TestFlag:
    temp_time = config.TestDate    # CPDC_TOUFEN
    currenttime = temp_time
    currenttime = datetime.datetime(currenttime.year, currenttime.month, currenttime.day, currenttime.hour, np.int(np.floor(currenttime.minute / int(config.samplingTimeMin)) * int(config.samplingTimeMin)))

count = 0
while(True):
    try:
        if not TestFlag:
            currenttime = datetime.datetime.now()
            currenttime = datetime.datetime(currenttime.year, currenttime.month, currenttime.day, currenttime.hour,\
                                            np.int(np.floor(currenttime.minute / int(config.samplingTimeMin)) * int(config.samplingTimeMin)))

        print("CURRENT TIME = {}, PROCESSING TIMESTAMP = {}  COUNT = {}".format(datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'), currenttime, count))

        ## Get data
        data = diagnosisflow.getRecentDataFromHbase(hbasedatatags, currenttime, config.samplingTimeMin*2)
        data = splitHbaseVector(data, hbasedatatags_vector)

        ## Calculate model
        (sql_result, hbase_result, calculated_time, SPCLocationResdf) = diagnosisflow.predictionAllModels(data)

        ## Write result to CSV
        if config.WriteCSV == 1:
            if (count % 1) == 0:
                if hbase_result is not None and len(hbase_result) != 0:
                    pd.concat(hbase_result,axis=1).fillna('').to_csv('testhbase.csv',index=True)
                if sql_result != [] and (sql_result is not None and len(hbase_result) != 0):
                    sqlall = [sql for sql in sql_result if sql_result is not None]
                    pd.concat(sqlall, axis=0).to_csv("testsql.csv".format(datetime.datetime.strftime(currenttime, '%Y%m%d%H%M')), index=True)

        ## Write result to SQL and NoSQL
        if config.WriteToSQL == 1:
            diagnosisflow.writeToSQL(sql_result, calculated_time)
            diagnosisflow.writeToSQL_SPCLocationResdf(SPCLocationResdf, currenttime)
        if config.WriteToHbase == 1:
            diagnosisflow.writeToHBase(hbase_result, calculated_time)

        ## Send alarm message
        if sql_result is not None and len(sql_result) != 0:
            sql_result = pd.concat(sql_result, ignore_index=True)
            if config.SendMail == 1:
                diagnosisflow.sendToMail(sql_result)
            if config.SendLine == 1:
                diagnosisflow.sendToLine(sql_result)

        count = count + 1
        if TestFlag:
            currenttime = currenttime + t_delta
            time.sleep(config.TestSleepTime)
            if count >= config.TestCount or currenttime > datetime.datetime.now():
                currenttime = temp_time
                count = 0
        else:
            time.sleep(config.samplingTime)

    except:
        Logger.Logger.logger.logger.error("CURRENT TIME = {}, PROCESSING TIMESTAMP = {}  COUNT = {} - PROCESSING SOME ERRORS! WAITING A MOMENT".format(datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'), currenttime, count))
        if TestFlag:
            time.sleep(config.TestSleepTime)
        else:
            time.sleep(config.samplingTime)

