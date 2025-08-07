#这是一个删除表格的代码
import numpy as np
from pymilvus import (
    connections,
    FieldSchema, CollectionSchema, DataType,
    Collection,
)

collection_name = "knowledge_test1"
host = "10.6.8.115"#填写你部署的milvus的地址,这里我是部署在了本地
port = 19530#milvus的端口
username = ""
password = ""

print("start connecting to Milvus")
connections.connect("default", host=host,port=port,user=username,password=password)

#指定表格
collection = Collection(collection_name)
collection.drop()