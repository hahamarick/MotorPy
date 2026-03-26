from ..MSPC.Singleton import singleton
import xml.etree.ElementTree as ET
import datetime

@singleton
class Configure(object):
    @staticmethod
    def getRootContent(rootName, xmlFileName=r'../config.xml'):
        tree = ET.parse(xmlFileName)
        root = tree.getroot()
        result = root.find(rootName)
        return result

    def __init__(self, xmlFileName=r'../config.xml'):
        ## xmlFileName
        self.xmlFileName = xmlFileName

        ## HBASE
        RootContent = self.getRootContent('HBASE_CONFIG', xmlFileName)
        self.hbase = {
            'host': RootContent.find('host').text,
            'port': int(RootContent.find('port').text),
            'tablename': RootContent.find('tablename').text,
            'tableoutputname': RootContent.find('tableoutputname').text,
            'cfname': RootContent.find('cfname').text,
            'columnname': RootContent.find('columnname').text
        }

        ## SQL
        RootContent = self.getRootContent('SQL_CONFIG', xmlFileName)
        self.sql = {
            'host': RootContent.find('host').text,
            'dbname': RootContent.find('dbname').text,
            'username': RootContent.find('username').text,
            'password': RootContent.find('password').text,
            'driver': RootContent.find('driver').text
        }

        ## AR model parameters
        RootContent = self.getRootContent('ARModel', xmlFileName)
        self.arconfig = {
            'arorder': int(RootContent.find('arorder').text),
            'fitpoints': int(RootContent.find('fitpoints').text),
            'arpredpoints': int(RootContent.find('arpredpoints').text),
            'defaultAlarmForMSPCFactor': float(RootContent.find('defaultAlarmForMSPCFactor').text),
            'resampling': str(RootContent.find('resampling').text)
        }

        ## DIAGNOSIS
        RootContent = self.getRootContent('Diagnosis', xmlFileName)
        self.samplingTime = int(RootContent.find('samplingTime').text)
        self.spclimitcount = int(RootContent.find('spclimitcount').text)
        self.mspclimitcount = int(RootContent.find('mspclimitcount').text)
        self.modelfolder = RootContent.find('modelfolder').text
        
        self.spctagstable = RootContent.find('spctagstable').text
        self.spcfreqlimittable = RootContent.find('spcfreqlimittable').text
        
        self.spcrestags = RootContent.find('spcrestags').text
        self.mspcmodels = RootContent.find('mspcmodels').text
        
        
        self.mspcrestags = RootContent.find('mspcrestags').text
        self.spectrumalarmcount = int(RootContent.find('spectrumalarmcount').text)

        ## samplijng time
        self.samplingTimeMin = self.samplingTime / 60

        ## AlarmRule
        RootContent = self.getRootContent('AlarmRule', xmlFileName)
        self.url_mail = RootContent.find('url_mail').text
        self.mailEventRule_ID = int(RootContent.find('mailEventRule_ID').text)

        ## Other
        RootContent = self.getRootContent('Other', xmlFileName)
        self.TestDate = datetime.datetime.strptime(RootContent.find('TestDate').text, '%Y-%m-%d %H:%M:%S')
        self.TestFlag = int(RootContent.find('TestFlag').text)
        self.TestOutput = int(RootContent.find('TestOutput').text)
        self.TestCount = int(RootContent.find('TestCount').text)
        self.TestSleepTime = int(RootContent.find('TestSleepTime').text)

        self.WriteCSV = int(RootContent.find('WriteCSV').text)

        self.WriteToHbase = int(RootContent.find('WriteToHbase').text)
        self.WriteToSQL = int(RootContent.find('WriteToSQL').text)

        self.SendMail = int(RootContent.find('SendMail').text)
        self.SendLine = int(RootContent.find('SendLine').text)

