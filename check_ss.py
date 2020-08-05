#!/usr/bin/env python3

import logging
import sys

from UXP_Utils import ListClients, ListMetod, RequestListMetod, etree
from fire import Fire


class Commands:
    '''
    Create CLI
    '''
    _client = None

    def __init__(self, ip, client, log=None, debug=False):
        '''

        :param ip:
        :param client:
        :param log:
        :param debug:
        '''
        level = logging.DEBUG if debug else logging.INFO
        log = sys.stdout if not log else log
        logging.basicConfig(
            stream=log,
            level=level,
            # format='%(asctime)s - %(levelname)s - %(name)s - %(message)s'
        )

        self.ip = ip
        self.client = client
        self.memberCode = None
        self.subsystemCode = None
        self.method = None

    def allowedMethods(self, memberCode=None, subsystemCode=None, ):
        '''

        :param memberCode:
        :param subsystemCode:
        :return:
        '''
        self.method = 'allowedMethods'
        self.memberCode = memberCode
        self.subsystemCode = subsystemCode
        return self._run()

    def listMethods(self, memberCode=None, subsystemCode=None, ):
        '''

        :param memberCode:
        :param subsystemCode:
        :return:
        '''
        self.method = 'listMethods'
        self.memberCode = memberCode
        self.subsystemCode = subsystemCode
        return self._run()

    def listClient(self, memberCode=None, subsystemCode=None, ):
        self.memberCode = memberCode
        self.subsystemCode = subsystemCode
        for i in ListClients(self.ip).ListClient(
                memberCode=self.memberCode,
                subsystemCode=self.subsystemCode):
            yield '=' * 100
            yield 'ЦОВ:       %s' % i.get('name')
            yield 'Підсистема %s' % i.get('uxp')

    def _run(self):
        logging.debug(
            'ip: %s, client: %s, memberCode: %s, subsystemCode: %s, method: %s',
            self.ip, self.client,
            self.memberCode, self.subsystemCode, self.method

        )
        cl = ListClients(self.ip)
        for i in cl.ListClient(
                memberCode=self.memberCode,
                subsystemCode=self.subsystemCode,
        ):
            yield '=' * 100
            yield 'ЦОВ:       %s' % i.get('name')
            yield 'Підсистема %s' % i.get('uxp')
            yield '-' * 100
            r_xml = RequestListMetod(
                self.client, i.get('id'), self.method
            ).xml
            lm = ListMetod(cl.ip).get_content(r_xml)
            logging.debug(etree.tostring(lm.response).decode('utf8'))

            if lm.SubsystemFault:
                err = lm.SubsystemFault
                yield 'ПОМИЛКА!!!'
                yield 'faultcode   : %s' % err.get('faultcode')
                yield 'faultstring : %s' % err.get('faultstring')
            elif lm.url:
                for u in lm.url:
                    yield 'UXP  : %s' % u.get('uxp')
                    yield 'WSDL : %s' % u.get('wsdl')
                    yield '.' * 100
            else:
                yield ('Немає зареєстрованих сервісів')

    @property
    def client(self):
        '''

        :return:
        '''
        return self._client

    @client.setter
    def client(self, value):
        '''

        :param value:
        :return:
        '''
        client = value.split('/')
        self._client = {
            'xRoadInstance': client[0],
            'memberClass': client[1],
            'memberCode': client[2],
            'subsystemCode': client[3]
        }


if __name__ == '__main__':
    Fire(Commands)
