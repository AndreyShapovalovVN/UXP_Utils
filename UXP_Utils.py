import logging

import requests
from lxml import etree

_logger = logging.getLogger('XRoad-Metods')

HEADERS = {'content-type': "text/xml"}


class RequestListMetod:
    '''
    Request methods
    '''
    _expr = "//*[local-name() = $parent]/*[local-name() = $name]"
    _xml = etree.fromstring('''
        <soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/" 
                          xmlns:xro="http://x-road.eu/xsd/xroad.xsd" 
                          xmlns:iden="http://x-road.eu/xsd/identifiers">
           <soapenv:Header>
              <xro:client iden:objectType="SUBSYSTEM">
                    <iden:xRoadInstance/>
                    <iden:memberClass/>
                    <iden:memberCode/>
                    <iden:subsystemCode/>
              </xro:client>
              <xro:service iden:objectType="SERVICE">
                    <iden:xRoadInstance/>
                    <iden:memberClass/>
                    <iden:memberCode/>
                    <iden:subsystemCode/>
                    <iden:serviceCode/>
              </xro:service>
              <xro:userId>?</xro:userId>
              <xro:id>?</xro:id>
              <xro:protocolVersion>4.0</xro:protocolVersion>
           </soapenv:Header>
           <soapenv:Body/>
        </soapenv:Envelope>
''')

    @property
    def xml(self):
        '''
        :return:
        '''
        return etree.tostring(self._xml)

    # @xml.setter
    def _mxml(self, **kwargs):
        self._SetHeader('client', kwargs['client'])
        self._SetHeader('service', kwargs['service'])
        self._SetMethod(kwargs['method'])

    def _SetHeader(self, parrent, value):
        _logger.debug(parrent, value)
        xRoadInstance = self._xml.xpath(
            self._expr, parent=parrent, name='xRoadInstance'
        )
        memberClass = self._xml.xpath(
            self._expr, parent=parrent, name='memberClass'
        )
        memberCode = self._xml.xpath(
            self._expr, parent=parrent, name='memberCode'
        )
        subsystemCode = self._xml.xpath(
            self._expr, parent=parrent, name='subsystemCode'
        )
        xRoadInstance[0].text = value.get('xRoadInstance')
        memberClass[0].text = value.get('memberClass')
        memberCode[0].text = value.get('memberCode')
        subsystemCode[0].text = value.get('subsystemCode')

    def _SetMethod(self, method):
        _logger.debug('methods')
        serviceCode = self._xml.xpath(
            self._expr, parent='service', name='serviceCode'
        )
        serviceCode[0].text = method
        body = self._xml.xpath(
            '*[local-name() = $name]', name='Body'
        )
        etree.SubElement(body[0], method)

    def __init__(self, client, service, method='listMethods'):
        '''
        :param client:
        :param service:
        :param method:
        '''
        arg = {'client': client, 'service': service, 'method': method}
        self._mxml(**arg)


class ListClients:
    '''
    Create list clients UXP
    '''
    _expr = "//*[local-name() = $parent]/*[local-name() = $name]"
    _ListClient = []

    @staticmethod
    def _attrib_localnames(tag):
        '''
        :param tag:
        :return:
        '''
        out = {}
        for name, value in tag.attrib.items():
            out[etree.QName(name).localname] = value
        return out

    def _parce_member(self, member):
        expr = self._expr[2:]

        if self._attrib_localnames(
                member.xpath(
                    '*[local-name() = $name]', name='id')[0]
        ).get('objectType') != 'SUBSYSTEM':
            _logger.debug('Member not found')
            return None, None, None

        name = member.xpath('*[local-name() = $name]', name='name')[0].text
        _logger.debug(name)

        _i = {
            'xRoadInstance': member.xpath(
                expr, parent='id', name='xRoadInstance')[0].text,
            'memberClass': member.xpath(
                expr, parent='id', name='memberClass')[0].text,
            'memberCode': member.xpath(
                expr, parent='id', name='memberCode')[0].text,
            'subsystemCode': member.xpath(
                expr, parent='id', name='subsystemCode')[0].text,
        }
        uxp = '/'.join((
            _i.get('xRoadInstance'),
            _i.get('memberClass'),
            _i.get('memberCode'),
            _i.get('subsystemCode'),
        ))
        return name, _i, uxp

    def __init__(self, ip):
        self.ip = ip

    @property
    def ip(self):
        '''
        :return:
        '''
        return self._ip

    @ip.setter
    def ip(self, value):
        '''
        :param value:
        :return:
        '''
        self._ip = value
        try:
            response = requests.get('http://%s/listClients' % self._ip,
                                    headers=HEADERS)
        except requests.exceptions.ConnectionError:
            _logger.error('Нет коннекта с хостом: %s', self._ip)
            raise requests.exceptions.ConnectionError
        else:
            _logger.debug(response.content)
            nxml = etree.fromstring(response.content)

            for member in nxml.xpath('*[local-name() = $name]', name='member'):
                name, id_service, uxp = self._parce_member(member)
                if id_service:
                    self._ListClient.append(
                        {'name': name, 'id': id_service, 'uxp': uxp})

    def ListClient(self, memberCode=None, subsystemCode=None):
        '''
        :param memberCode:
        :param subsystemCode:
        :return:
        '''
        if isinstance(memberCode, int):
            memberCode = str(memberCode)
        clients = []
        if memberCode and not subsystemCode:
            for client in self._ListClient:
                if client['id'].get('memberCode') == memberCode:
                    clients.append(client)
        elif subsystemCode and not memberCode:
            for client in self._ListClient:
                if client['id'].get('subsystemCode') == subsystemCode:
                    clients.append(client)
        elif memberCode and subsystemCode:
            for client in self._ListClient:
                if client['id'].get(
                        'memberCode') == memberCode and client['id'].get(
                    'subsystemCode') == subsystemCode:
                    clients.append(client)
        else:
            clients = self._ListClient
        return clients


class ListMetod:
    '''
    Create list methods UXP
    '''
    EXPR = '//*[local-name() = $lmr]/*[local-name() = $service]'
    _response = None
    _url = []
    _subsystem_fault = None

    def __init__(self, ip, payload=None):
        self.ip = ip
        self.payload = payload

    @property
    def response(self):
        '''
        :return:
        '''
        return self._response

    @property
    def url(self):
        '''
        :return:
        '''
        return self._url

    @property
    def SubsystemFault(self):
        '''
        :return:
        '''
        return self._subsystem_fault

    @SubsystemFault.setter
    def SubsystemFault(self, value):
        '''
        :param value:
        :return:
        '''
        self._subsystem_fault = {
            'faultcode': value.find('faultcode').text,
            'faultstring': value.find('faultstring').text,
        }
        _logger.debug(self.SubsystemFault)

    @url.setter
    def url(self, value):
        '''
        :param value:
        :return:
        '''
        self._url = []
        for item in value:
            self._url.append({
                'uxp': self.url_uxp(item),
                'wsdl': self.url_wsdl(item),
            })

    def url_uxp(self, value):
        '''
        :param value:
        :return:
        '''
        sdict = self._todict(value)
        _logger.debug(sdict)
        url_service = ''
        for key in sdict.keys():
            if sdict.get(key):
                url_service = url_service + sdict[key] + '/'
        return url_service[:-1]

    def url_wsdl(self, value):
        '''
        :param value:
        :return:
        '''
        sdict = self._todict(value)
        sdict['version'] = sdict['serviceVersion']
        del sdict['serviceVersion']

        return requests.Request('GET', 'http://%s/wsdl' % self.ip,
                                params=dict(sdict)).prepare().url

    @staticmethod
    def _todict(xml):
        def get_text(tag):
            if tag:
                return tag[0].text
            return None

        expr = '*[local-name() = $name]'
        return {
            'xRoadInstance': get_text(xml.xpath(expr, name='xRoadInstance')),
            'memberClass': get_text(xml.xpath(expr, name='memberClass')),
            'memberCode': get_text(xml.xpath(expr, name='memberCode')),
            'subsystemCode': get_text(xml.xpath(expr, name='subsystemCode')),
            'serviceCode': get_text(xml.xpath(expr, name='serviceCode')),
            'serviceVersion': get_text(xml.xpath(expr, name='serviceVersion')),
        }

    @response.setter
    def response(self, value):
        '''
        :param value:
        :return:
        '''
        self._response = value
        fault = value.xpath('//*[local-name() = $fault]', fault='Fault')
        if fault:
            self.SubsystemFault = fault[0]
        service = value.xpath(
            self.EXPR, lmr='listMethodsResponse', service='service')
        if service:
            self.url = service

    def get_content(self, payload=None):
        '''
        :param payload:
        :return:
        '''
        self.payload = payload
        _logger.debug(payload)
        am = requests.post(
            'http://%s' % self.ip, data=self.payload, headers=HEADERS)
        _logger.debug(am.content)
        if not am.content:
            raise Exception('Empty content')
        try:
            self.response = etree.fromstring(am.content)
        except Exception as err:
            _logger.error(err)
            raise err
        else:
            return self
