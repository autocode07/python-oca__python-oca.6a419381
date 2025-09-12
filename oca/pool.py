# -*- coding: UTF-8 -*-
import xml.etree.ElementTree as ET

from .exceptions import OpenNebulaException


class WrongNameError(OpenNebulaException):
    pass


class WrongIdError(OpenNebulaException):
    pass

def extractString(xml_or_string):
    if isinstance(xml_or_string, str):
        return xml_or_string

    # Py2 compatibility
    try:
        if isinstance(xml_or_string, unicode):
            return xml_or_string
    except NameError:
        pass

    return xml_or_string.text or ''

class Template(object):
    def __init__(self, xml_element, multiple=[]):
        self.xml = ET.tostring(xml_element)
        self.xml_element = xml_element
        self.multiple = multiple
        self.parse()

    def parse(self):
        for element in self.xml_element:
            tag = element.tag
            if tag in self.multiple:
                self.parse_multiple(tag, element)
            else:
                setattr(self, tag.lower(), element.text)

    def parse_multiple(self, tag, element):
        attr = tag.lower() + 's'
        attr_list = getattr(self, attr, [])

        class_obj = type(tag.capitalize(), (Template,), {})

        attr_list.append(class_obj(element))
        setattr(self, attr, attr_list)


class XMLElement(object):
    XML_TYPES = {}

    def __init__(self, xml=None):
        """TODO: Implement this function"""
        if xml is not None:
            if isinstance(xml, str):
                self.xml = ET.fromstring(xml)
            else:
                self.xml = xml
        else:
            self.xml = None

    def _initialize_xml(self, xml, root_element):
        """TODO: Implement this function"""
        if isinstance(xml, str):
            self.xml = ET.fromstring(xml)
        else:
            self.xml = xml
        
        # If root_element is specified, find that element in the XML
        if root_element and self.xml.tag != root_element:
            root = self.xml.find(root_element)
            if root is not None:
                self.xml = root

    def __getitem__(self, key):
        """TODO: Implement this function"""
        if self.xml is None:
            raise KeyError(key)
        
        element = self.xml.find(key)
        if element is not None:
            return extractString(element)
        
        # Try case-insensitive search
        for child in self.xml:
            if child.tag.upper() == key.upper():
                return extractString(child)
        
        raise KeyError(key)

    def __getattr__(self, name):
        """TODO: Implement this function"""
        if name.startswith('_') or self.xml is None:
            raise AttributeError(name)
        
        # Try to find element with exact name
        element = self.xml.find(name.upper())
        if element is not None:
            value = extractString(element)
            return self._convert_types().get(name.upper(), lambda x: x)(value)
        
        # Try case-insensitive search
        for child in self.xml:
            if child.tag.lower() == name.lower():
                value = extractString(child)
                return self._convert_types().get(child.tag, lambda x: x)(value)
        
        raise AttributeError(name)

    def _convert_types(self):
        """TODO: Implement this function"""
        default_types = {
            'ID': int,
            'UID': int, 
            'GID': int,
            'UNAME': str,
            'GNAME': str,
            'NAME': str,
        }
        
        # Merge class-level XML_TYPES with defaults
        types = default_types.copy()
        types.update(self.XML_TYPES)
        return types


class Pool(list, XMLElement):
    def __init__(self, pool, element, client):
        super(Pool, self).__init__()

        self.pool_name = pool
        self.element_name = element
        self.client = client

    def info(self, filter=-3, range_start=-1, range_end=-1, *args):
        '''
        Retrives/Refreshes resource pool information

        ``filter``
            Filter flag. By defaults retrives only connected user reources.

        ``range_start``
            Range start ID. -1 for all

        ``range_end``
            Range end ID. -1 for all
        '''
        self[:] = []
        data = self.client.call(self.METHODS['info'], filter,
                                        range_start, range_end, *args)
        self._initialize_xml(data, self.pool_name)
        for element in self.xml.findall(self.element_name):
            self.append(self._factory(element))

    def _factory(self):
        pass

    def get_by_id(self, id):
        for i in self:
            if i.id == id:
                return i
        raise WrongIdError()

    def get_by_name(self, name):
        for i in self:
            if i.name == name:
                return i
        raise WrongNameError()


class PoolElement(XMLElement):
    def __init__(self, xml, client):
        super(PoolElement, self).__init__(xml)
        self.client = client

    @classmethod
    def new_with_id(cls, client, element_id):
        '''
        Retrives object which id equals ```id```.

        Arguments

        ```client```
           oca.Client object.
        ```element_id``
           object id.
        '''
        element = cls.ELEMENT_NAME
        xml = '<{0}><ID>{1}</ID></{0}>'.format(element, element_id)
        obj = cls(xml, client)
        obj.id = int(obj.id)
        return obj

    def info(self, *args):
        data = self.client.call(self.METHODS['info'], self.id)
        self._initialize_xml(data, self.ELEMENT_NAME)

    def delete(self):
        '''
        Deletes current object from the pool
        '''
        self.client.call(self.METHODS['delete'], self.id)

    def clone(self, name=''):
        '''
        Creates a clone of an elemet
        ``name``
            name of a target element
        '''
        self.client.call(self.METHODS['clone'], self.id, name)

