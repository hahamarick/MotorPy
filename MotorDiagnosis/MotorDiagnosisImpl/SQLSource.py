from ..MSPC import Logger
# import MySQLdb as mysqldb
import pyodbc as mysqldb
import pyodbc as msdb
import sys
import numpy as np
import pandas as pd
from ..MotorDiagnosisImpl.Util import Util
class SQLSource(object):
    sqlsource = None
    def initial(self, host, dbname, username, password):
        self.logger = Logger.Logger.logger.logger
        self.host = host
        self.username = username
        self.password = password
        self.dbname = dbname
        self.db = None
        self.USEMYSQL = False

    def disconnect(self):
        if self.db is not None:
            self.db.rollback()
            self.db.close()
            self.db = None
            
    def connect(self):
        if self.db is not None:
            self.db.close()        
        try:
            if self.USEMYSQL:
                self.db = mysqldb.connect(self.host, self.username, self.password, self.dbname)
            else:                 
                # self.db = msdb.connect("Driver={ODBC Driver 17 for SQL Server};Server=%s;"\
                #         "Database=%s;uid=%s;pwd=%s;"\
                #         %(self.host, self.dbname, self.username, self.password))
                self.db = msdb.connect("Driver={SQL Server};Server=%s;" \
                                      "Database=%s;uid=%s;pwd=%s;" \
                                      % (self.host, self.dbname, self.username, self.password))
        except:
            self.logger.error("connect to sql error:" + str(sys.exc_info()[0]))
            if self.db is not None:
                self.db.close()
    def __init__(self, sqlconfig):
        return self.initial(sqlconfig['host'], sqlconfig['dbname']\
            ,sqlconfig['username'], sqlconfig['password'])

    def getDataFromSQL(self, tags, tablename, whereStatement = None):
        self.connect()
        if self.db is None:
            self.logger.error("sql does not connect")
            return None
        reslist = []
        if self.USEMYSQL:
            tags = Util.convertListToStr(['`%s`' % tag for tag in tags]) 
        else:
            tags = Util.convertListToStr(["%s" % tag for tag in tags]) 
        #tmpstr = Util.convertListToStr(withq, ",")
        if whereStatement is None:
            selectSyntax = "SELECT %s FROM %s" % (tags, tablename)    
        else:
            if not self.USEMYSQL:
                whereStatement = whereStatement.replace("`","")
            selectSyntax = "SELECT %s FROM %s WHERE %s" % (tags, tablename, whereStatement)
        self.logger.info ("read SQL:" + selectSyntax)
        cursor = self.db.cursor()
        try:
            cursor.execute(selectSyntax)
            records = cursor.fetchall()            
            for row in records:                
                reslist.append(row)
            cursor.close()
        except:
            self.logger.error("read from mysql error:" + str(sys.exc_info()[0]))
        self.disconnect()    
        return reslist


    def getDataFrameFromSQL(self, tags, tablename, whereStatement = None):
        rows = self.getDataFromSQL(tags, tablename, whereStatement)
        if (rows == None):
            return pd.DataFrame()
        else:
            return pd.DataFrame([list(row) for row in rows],columns=tags)


    def writeToSQL(self, tagValuePairsis, tablename):
        self.connect()
        if self.db is None:
            self.logger.error("sql does not connect")
            return None
        insertSyntaxs = []
        firstinsert = True
        for tagValuePairsi in tagValuePairsis:
            tags = []
            values = []     
            for k,v in tagValuePairsi:
                if self.USEMYSQL:
                    tags.append("`%s`" % k)
                    values.append("\"%s\"" % str(v))
                else:
                    tags.append("%s" % k)
                    values.append("'%s'" % str(v))
            tags = Util.convertListToStr(tags, ",")
            values = Util.convertListToStr(values, ",")
            if self.USEMYSQL:
                insertSyntax = "INSERT %s INTO (%s) VALUES (%s)" %(tags, tablename, values)
                insertSyntaxs.append(insertSyntax)
            else:
                if firstinsert:
                    insertSyntax = "INSERT INTO %s (%s) VALUES (%s)" %(tablename, tags, values)
                    insertSyntaxs.append(insertSyntax)
                    firstinsert = False
                else:
                    insertSyntaxs.append("(%s)" %(values))
                
        if self.USEMYSQL:    
            insertSyntaxs = '\n'.join(insertSyntaxs)
        else:
            insertSyntaxs = ','.join(insertSyntaxs)
        self.logger.info ("write data to SQL:" + insertSyntaxs)
        cursor = self.db.cursor()
        try:
            cursor.execute(insertSyntaxs)
            self.db.commit()
        except:
            self.logger.error("write data to sql error:" + str(sys.exc_info()[0]))
        self.disconnect()    
        return insertSyntax
    
    def updateSQL(self, tagValuePairsis, whereStatementArray, tablename):
        self.connect()
        if self.db is None:
            self.logger.error("sql does not connect")
            return None
        if len(tagValuePairsis) !=  len(whereStatementArray):
            self.logger.error("length of where statements is not same as tagvalue pairs")
            return None
        updateSyntaxs = []
        for tagValuePairsi,whereStatement in zip(tagValuePairsis, whereStatementArray):
            if self.USEMYSQL:
                tagvalue = ["`%s` = \"%s\"" %(k,str(v)) for k,v in tagValuePairsi]
            else:
                tagvalue = ["%s = \'%s\'" %(k,str(v)) for k,v in tagValuePairsi]
                whereStatement = whereStatement.replace("`","")
            tagvalue = ','.join(tagvalue)
            if self.USEMYSQL:
                updateSyntax = "UPDATE %s SET (%s) WHERE %s" %(tablename, tagvalue, whereStatement)
            else:
                updateSyntax = "UPDATE %s SET %s WHERE %s" %(tablename, tagvalue, whereStatement)
            updateSyntaxs.append(updateSyntax)
        updateSyntaxs = '\n'.join(updateSyntaxs)
        self.logger.info ("update SQL:" + updateSyntaxs)
        cursor = self.db.cursor()
        try:
            cursor.execute(updateSyntaxs)
            self.db.commit()
        except:
            self.logger.error("update data to sql error:" + str(sys.exc_info()[0]))
        self.disconnect()    
        return updateSyntaxs
    
    
    def __compseColumValuePairs(self, df):
        if (df is None or len(df) == 0):
            return None
        tagValuePairsis = []
        for col,v in zip(df.columns, df.values[-1]):
            if isinstance(v, np.ndarray):
                tagValuePairsis.append(col,Util.convert1DNumpyToStr(v))
            else: 
                tagValuePairsis.append((col,v))
        return tagValuePairsis
        
    
    def writeToSQLFromDataFrame(self, df, tablename):
        tagValuePairsis = self.__compseColumValuePairs(df)
        return self.writeToSQL(tagValuePairsis, tablename)

    #dfs: array of data frame
    def writeToSQLFromDataFrames(self, dfs, tablename):
        tagValuePairsis = []
        for df in dfs:
            for idx in range(len(df)):
                insertedrow = self.__compseColumValuePairs(df.iloc[idx:idx+1])
                if (insertedrow != None):
                    tagValuePairsis.append(insertedrow)
        return self.writeToSQL(tagValuePairsis, tablename)   
    
    def updateToSQLFromDataFrame(self, df, whereStatementArray, calculatedtime, tablename):
        tagValuePairsis = self.__compseColumValuePairs(df)

        self.connect()
        if self.db is None:
            self.logger.error("sql does not connect")
            return None
        if len(tagValuePairsis) != len(whereStatementArray):
            self.logger.error("length of where statements is not same as tagvalue pairs")
            return None       

        for i in range(len(whereStatementArray)):
            tagvalue = 'Real_Value={}, Updated_datetime=\'{}\''.format(tagValuePairsis[i][1], calculatedtime.strftime('%Y-%m-%d %H:%M:%S')) 
            updateSyntax = "UPDATE %s SET %s WHERE %s" %(tablename, tagvalue, whereStatementArray[i])
            cursor = self.db.cursor()
            try:
                cursor.execute(updateSyntax)
                self.db.commit()
            except:
                self.logger.error("update data to sql error:" + str(sys.exc_info()[0]))

        self.disconnect()           
        return updateSyntax
    
