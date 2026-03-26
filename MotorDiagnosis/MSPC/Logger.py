import logging

class Logger(object):
    class __LoggerInst(object):
        def __init__(self):
            self.logger = logging.getLogger('MotorDiagnosis')
            self.msg_StreamHandler = logging.StreamHandler()
            self.msg_FileHandler = logging.FileHandler('MotorDiagnosis.log')
            self.msg_StreamHandler.setLevel(logging.WARNING )
            self.msg_FileHandler.setLevel(logging.WARNING)
            self.formater = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            self.msg_StreamHandler.setFormatter(self.formater)
            self.msg_FileHandler.setFormatter(self.formater)
            self.logger.addHandler(self.msg_StreamHandler)
            self.logger.addHandler(self.msg_FileHandler)

    logger = __LoggerInst()



## backup
"""
import logging
from .Singleton import singleton


class Logger(object):
    @singleton
    class __LoggerInst(object):
        def __init__(self):
            self.logger = logging.getLogger('MotorDiagnosis')
            self.__ch = logging.StreamHandler()
            self.__fn = logging.FileHandler('MotorDiagnosis.log')
            # default level
            self.__ch.setLevel(logging.DEBUG)
            self.__fn.setLevel(logging.DEBUG)
            self.formater = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            self.__ch.setFormatter(self.formater)
            # self.__fh.setFormatter(self.formater)
            self.logger.addHandler(self.__ch)
            # self.logger.addHandler(self.__fh)

    logger = __LoggerInst()
"""