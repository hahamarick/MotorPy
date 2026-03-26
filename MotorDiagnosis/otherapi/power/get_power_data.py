from glob import glob
import os
import paho.mqtt.publish as publish
import numpy as np
import datetime
import xml.etree.ElementTree as ET
import timefun
import time

def mqtt_publish(msg, MQTT_INFO):
    host = MQTT_INFO["host"]
    topic = MQTT_INFO["topic"]
    client_id = MQTT_INFO["client_id"]
    auth = {"username": MQTT_INFO["username"], "password": MQTT_INFO["password"]}
    payload = msg

    if auth["username"] == None:
        publish.single(topic, payload, qos=1, hostname=host, client_id=client_id)
    else:
        publish.single(topic, payload, qos=1, hostname=host, client_id=client_id, auth=auth)

def json_string(date, msg):
    json_msg = "{\"ITRI\": {\"Vibration\": {\"RegisterData\": {\"TimeStamp\": \"%s\", \"RawData\": %s}}}}" % (
    date, msg)
    return json_msg

def loadCSV(csvFileName):
    data = np.genfromtxt(csvFileName, delimiter=',')
    freq = data[:, 0]
    col_label = np.array([i for i in range(8)]) + 1
    data = data[:, 1 : 9]
    return freq, data, col_label

def mqtt_GetInfo(file_mxl):
    tree = ET.parse(file_xml)
    root = tree.getroot()
    ret = root.find('MQTT_CONFIG')
    host = ret.find('host').text
    topic = ret.find('topic').text
    username = ret.find('username').text
    password = ret.find('password').text
    client_id = ret.find('client_id').text
    LoadPath = ret.find('LoadPath').text

    MQTT_INFO = {
        "host": host,
        "topic": topic,
        "username": username,
        "password": password,
        "client_id": client_id,
        "LoadPath": LoadPath
    }
    return MQTT_INFO

if __name__ == '__main__':
    file_xml = 'config.xml'
    MQTT_INFO = mqtt_GetInfo(file_xml)
    # dt = datetime.datetime(2017, 11, 15, 0, 0)
    dt_temp = []
    while True:
        dt = timefun.get_datetime(datetime.datetime.now())
        # dt = dt + datetime.timedelta(seconds=300)
        time.sleep(1)

        dir = "{:0>4d}{:0>2d}{:0>2d}".format(dt.year, dt.month, dt.day)

        # check FilePath
        FilePath = os.path.join(MQTT_INFO["LoadPath"], dir)
        print("Time is {}, FilePath = {}, ".format(dt, FilePath))
        if not os.path.isdir(FilePath):
            print("FilePath is not exist!")
            continue

        # check FileList
        FileList = glob(FilePath + "\\*ACC*.csv")
        if FileList == []:
            print("FileList is empty!")
            continue

        csvFileName = FileList[-1]
        dt_file = csvFileName.split("\\")[-1][0:12]
        dt_file = datetime.datetime(int(dt_file[0:4]), int(dt_file[4:6]), int(dt_file[6:8]), int(dt_file[8:10]),
                                    int(dt_file[10:12]), 0)
        # check dt
        if not(np.abs(timefun.date2sec(dt) - timefun.date2sec(dt_file)) <= 3600 and dt_file != dt_temp):
            print("dt is not correct!")
            continue

        np.set_printoptions(threshold=np.nan)
        freq, data, col_label = loadCSV(csvFileName)
        TimeStamp = "{:0>4d}-{:0>2d}-{:0>2d} {:0>2d}:{:0>2d}:{:0>2d}".format(dt.year, dt.month, dt.day, dt.hour,
                     5 * int(dt.minute / 5), 0)
        for i in range(8):
            TagName = "P0001.{}.Vector.RealTime.Freq".format(i + 1)
            f = freq
            x = data[:, i]
            TagValue_freq = np.array2string(f, formatter={'float': lambda f: "%.1f" % f}, separator=',')
            TagValue_freq = ''.join(c for c in TagValue_freq if c not in '[]\n ;')
            TagValue_amp = np.array2string(x, formatter={'float': lambda x: "%.4f" % x}, separator=',')
            TagValue_amp = ''.join(c for c in TagValue_amp if c not in '[]\n ;')
            TagValue = "[freq:" + TagValue_freq + "]" + "[amp:" + TagValue_amp + "]"
            msg = "[{{\"TagName\": \"{}\", \"TagValue\": \"{}\", \"Quality\": \"{}\"}}]".format(TagName, TagValue, "192")
            json_msg = json_string(TimeStamp, msg)
            try:
                mqtt_publish(json_msg, MQTT_INFO)
            except:
                print("mqtt translate failure!")

            print("CH_{} mqtt message send success!".format(i + 1))
            dt_temp = dt_file