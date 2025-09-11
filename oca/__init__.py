def call(self, function, *args):
    '''
    Calls rpc function.

    Arguments

    ``function``
       OpenNebula xmlrpc funtcion name (without preceding 'one.')

    ``args``
       function arguments

    '''
    try:
        func = getattr(self.server.one, function)
        ret = func(self.one_auth, *args)
        try:
            is_success, data, return_code = ret
        except ValueError:
            data = ''
            is_success = False
    except socket.error as e:
        #connection error
        raise e
    if not is_success:
        raise OpenNebulaException(data)
    return data