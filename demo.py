#!/usr/bin/python
# -*- coding: utf-8 -*-
import json
import urllib2
from urllib2 import URLError

class ZabbixAPI:
    def __init__(self):
        self.__url = 'http://10.168.23.35:24187/api_jsonrpc.php'
        # 这里账号密码被写死了
        self.__user = 'TS'
        self.__password = ''
        self.__header = {"Content-Type": "application/json-rpc"}
        self.__token_id = self.UserLogin()

    #登陆获取token
    def UserLogin(self):
        data = {
            "jsonrpc": "2.0",
            "method": "user.login",
            "params": {
                "user": self.__user,
                "password": self.__password
            },
            "id": 0,
        }
        return self.PostRequest(data)

    #推送请求
    def PostRequest(self, data):
        request = urllib2.Request(self.__url,json.dumps(data).encode('utf-8'),self.__header)
        result = urllib2.urlopen(request)
        response = json.loads(result.read().decode('utf-8'))
        try:
            # print response
            result = response['result']
            return result
        except KeyError:
            raise KeyError

    #主机列表
    def HostGet(self,hostid=None,hostip=None):
        data = {
            "jsonrpc":"2.0",
            "method":"host.get",
            "params":{
                "output":"extend",
                #   "selectGroups": "extend",
                #  "selectParentTemplates": ["templateid","name"],
                "selectInterfaces": ["interfaceid","ip"],
                #    "selectInventory": ["os"],
                #   "selectItems":["itemid","name"],
                #    "selectGraphs":["graphid","name"],
                #    "selectApplications":["applicationid","name"],
                #    "selectTriggers":["triggerid","name"],
                #    "selectScreens":["screenid","name"]
            },
            "auth": self.__token_id,
            "id":1,
        }
        if hostid:
            data["params"]={
                "output": "extend",
                "hostids": hostid,
                "sortfield": "name"
            }
        return self.PostRequest(data)

    #主机列表
    def HostCreate(self,hostname,hostip,groupid=None,templateid=None):
        data = {
            "jsonrpc":"2.0",
            "method":"host.create",
            "params": {
                "host": hostname,
                "interfaces": [
                    {
                        "type": 1,
                        "main": 1,
                        "useip": 1,
                        "ip": hostip,
                        "dns": "",
                        "port": "10050"
                    }
                ],
                "groups": [
                    {
                        "groupid": groupid
                    }
                ],
                "templates": [
                    {
                        "templateid": templateid
                    }
                ]
            },
            "auth": self.__token_id,
            "id":1,
        }
        return self.PostRequest(data)

    #主机组列表
    def HostGroupGet(self,hostid=None,itemid=None):
        data = {
            "jsonrpc":"2.0",
            "method":"hostgroup.get",
            "params":{
                "output": "extend",
                "hostids": hostid,
                "itemids": itemid,
                "sortfield": "name"
            },
            "auth": self.__token_id,
            "id":1,
        }
        return self.PostRequest(data)

    #监控项列表
    def ItemGet(self,hostid=None,itemid=None,hostName=None):
        commonKey = [
            #  "system.uptime",
            #  "vm.memory.pused",
            "system.cpu.util",
            "net.if.in",
            "net.if.out",
            "net.if.status",
            "icmpping",
            "icmppingsec",
            #  "vfs.fs.pused",
            #  "vm.memory.total",
            #  "vm.memory.used",
            "vfs.fs.size[/,pused]",
            "vm.memory.utilization",
            "vm.memory.util",
            "bigip.failover",
            "bigip.net.pause",
            "bigip.net.in.bytes.rate",
            "bigip.net.out.bytes.rate",
            # "bigip.cpu.usageratio.5m",
            # "bigip.disktable.totalblocks",
            # "bigip.memory.used[0]"
        ]
        specKey = ["f5.status"]
        specHostId = ['10084']
        if hostid in specHostId:
            commonKey = specKey
        data = {
            "jsonrpc":"2.0",
            "method": "item.get",
            "params": {
                "output": "extend",
                "hostids": hostid,
                "itemids": itemid,
                "sortfield": "name",
                "search": {
                    "key_":commonKey
                },
                "searchByAny": "true"
            },
            "auth": self.__token_id,
            "id":1,
        }
        unProcessedResult = self.PostRequest(data)
        result = self.getProcessedResult(unProcessedResult,hostName)
        return result

    # 对某个主机的result取出所需的数据
    def getProcessedResult(self,unProcessedResult,hostName):
        def formatResult(hostName,dict):
            # 以CPU_utilization{hostname="DG-TLB115",for="#196608"} 22
            name = dict['name']
            #label_name = name.split(':')[0].strip()
            label_name = name;
            if name.find(":")!=-1:
                # 有":"号
                metric_name = name.split(':')[-1].strip()
                metric_name = metric_name.replace(' ','_')
            else:
                metric_name = label_name
            metric_name = metric_name.replace(' ','_')
            metric_name = metric_name.replace('-','_')
            metric_name = metric_name.replace(',','_')
            lastvalue = dict['lastvalue']
            fmatRst= str(metric_name)+"{hostname=\""+hostName+"\",for=\""+label_name+"\"} "+str(lastvalue)
            return fmatRst
        result = []
        for dict in unProcessedResult:
            fmatRst = formatResult(hostName,dict)
            result.append(fmatRst)
        return result

    #模板列表
    def TemplateGet(self, hostid=None,templateid=None):
        data = {
            "jsonrpc":"2.0",
            "method": "template.get",
            "params": {
                "output": "extend",
                "hostids": hostid,
                "templateids": templateid,
                "sortfield": "name"
            },
            "auth": self.__token_id,
            "id":1,
        }
        return self.PostRequest(data)

def main():
    zapi=ZabbixAPI()
    token=zapi.UserLogin()
    #print('token is',token)
    hosts=zapi.HostGet()
    #print('hosts info is',hosts)
    # 对获取到的所有主机进行监控项的遍历
    for i in range(len(hosts)):
        items=zapi.ItemGet(hostid=hosts[i]['hostid'],hostName=hosts[i]['name'])
        for item in items:
            print item+'\n'

if __name__ == '__main__':
    main()