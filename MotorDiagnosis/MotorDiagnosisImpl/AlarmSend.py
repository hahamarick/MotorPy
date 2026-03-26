import sys
import os
sys.path.append(os.getcwd().replace('\\MotorDiagnosis', ''))

from MotorDiagnosis.MotorDiagnosisImpl.Configure import Configure
import pandas as pd
import json
import requests

class AlarmSend(object):
    def __init__(self):
        self.__token = 'K7aku6hffdCl412JKHlVUvb1I9Pc2HmNLvTbcegZHHp'  # 頭份監控異常警報
        self.mailEventRule_ID = 6
        self.UserID = 'admin'
        self.url_mail = "http://192.168.69.220/ws/event/newEvent"   # TOUFEN
        self.url_line = "https://notify-api.line.me/api/notify"
        self.status_code = []
        self.MailParameter = ["Event Type", "Tag Location", "Op value", "Alarm value"]
        self.Evnet_msg = "%s Tag:%s, OP:%2.3f, LIMIT:%s"
        self.Line_msg = "%s Tag:%s, OP:%2.3f, LIMIT:%s"

    def __dfconverthtml(self, df):
        msg = "<h5>%s</h5>"%(df['BeginTime']) + "<table border=\"1px\" style=\"border: 1px solid; border-collapse:collapse; font-size:12px;\">"
        msg = msg + "<tr>"
        msg += "<td style=\"border: 1px solid;\">%s</td>"% (self.MailParameter[0])
        msg += "<td style=\"border: 1px solid;\">%s</td>" % (self.MailParameter[1])
        msg += "<td style=\"border: 1px solid;\">%s</td>" % (self.MailParameter[2])
        msg += "<td style=\"border: 1px solid;\">%s</td>" % (self.MailParameter[3])
        msg = msg + "</tr>" + "<tr>"
        msg += "<td style=\"border: 1px solid;\">%s</td>"% (df['Category'])
        msg += "<td style=\"border: 1px solid;\">%s</td>" % (df['MachineName'] + ('-' + 'MSPC' if (df['Category'] == 'T2' or df['Category'] == 'SPE') else '-' + df['Location']))
        msg += "<td style=\"border: 1px solid;\">%2.3f</td>" % (float(df['OperatePoint']))
        msg += "<td style=\"border: 1px solid;\">%s</td>" % (str(df['AlarmPoint']).split(',')[0])
        msg = msg + "</tr>" + "</table>"
        return msg

    def __dfconvetmsg(self, df):
        return self.Evnet_msg%(df['BeginTime'],
                                   df['MachineName'] + ('-' + 'MSPC' if (df['Category'] == 'T2' or df['Category'] == 'SPE') else '-' + df['Location']),
                                   float(df['OperatePoint']),
                                   str(df['AlarmPoint']).split(',')[0])

    def __dfsconverttoeventlist(self, dfs):
        mailmsgs = []
        for idx in range(len(dfs)):
            msgDict = {
                "EventName": "Vibration_%s_%s_%s"%(dfs.loc[idx]['MachineName'], dfs.loc[idx]['Location'], dfs.loc[idx]['Category']),
                "EventRule_ID": str(self.mailEventRule_ID),
                "Event_DateTime": dfs.loc[idx].BeginTime,
                "MailContentPara": self.__dfconverthtml(dfs.loc[idx]),
                "PushContentPara": '',
                "MmsContentPara":  self.__dfconvetmsg(dfs.loc[idx]),
                "UserID": self.UserID,
                "SendorNot": 'true' if dfs.loc[idx].SendAlarm else 'false'}
            mailmsgs.append(json.dumps(msgDict))
        return mailmsgs

    def msgwritetosql(self, sqlresdfs):
        self.status_code = []
        jsonmsgs = self.__dfsconverttoeventlist(sqlresdfs)
        for msg in jsonmsgs:
            # print(msg)
            self.status_code.append(requests.post(self.url_mail, headers={'Content-Type': 'application/json'}, data=msg))
        return self.status_code

    def __lineNotify(self, msg):
        headers = {
            "Authorization": "Bearer " + self.__token,
            "Content-Type": "application/x-www-form-urlencoded"
        }
        try:
            r = requests.post(self.url_line, headers=headers, params={'message': msg})
        except:
            print("Send Line message error!, Msg = {}".format(msg))
            return -1
        return r.status_code

    def msgsendtoline(self, sqlresdfs):
        self.status_code = []
        for idx in range(len(sqlresdfs)):
            df = sqlresdfs.loc[idx]
            msg = self.Line_msg%(df['BeginTime'],
                                    df['MachineName'] + ('' if (df['Category'] == 'T2' or df['Category'] == 'SPE') else '-' + df['Location']) + '-' +\
                                      ('MSPC_' + df['Category'] if (df['Category'] == 'T2' or df['Category'] == 'SPE') else df['Category']),\
                                    df['OperatePoint'],
                                    df['AlarmPoint'].split(',')[0])
            self.status_code.append(self.__lineNotify(msg))
        return self.status_code

if __name__ == '__main__':
    xmlfile = r"C:\Users\970360\PycharmProjects\MotorPy\MotorDiagnosis\sqlmessage4.csv"
    dfs = pd.read_csv(xmlfile)

    config = Configure(r'C:\Users\970360\PycharmProjects\MotorPy\config.xml')

    alarmsend = AlarmSend()
    alarmsend.url_mail = config.url_mail
    alarmsend.mailEventRule_ID = config.mailEventRule_ID
    alarmsend.UserID = ''

    ret_mail = alarmsend.msgwritetosql(dfs)
    print(ret_mail)

    # ret_line = alarmsend.msgsendtoline(dfs)
    # print(ret_adminline)

