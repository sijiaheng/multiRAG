#这里是创建一个collection的代码
#在插入数据之前需要先创建一个表，如果已经存在就不需要再创建了，只需要按照格式插入数据即可。
#这个是一个创建一个可使用的表格的代码
import numpy as np
from pymilvus import (
    connections,
    FieldSchema, CollectionSchema, DataType,
    Collection,
)
#collection的概念就类似于mysql里的一张表

collection_name = "geosciences"
host = "10.6.8.115"#填写你部署的milvus的地址,这里我是部署在了本地
port = 19530#milvus的端口
username = ""
password = ""
dim = 1024


print("start connecting to Milvus")
connections.connect("default", host=host,port=port,user=username,password=password)

fields = [
    FieldSchema(name="filename", dtype=DataType.VARCHAR, max_length=200, is_primary=True),
    FieldSchema(name="num", dtype=DataType.INT16),#我认为16就够了
    FieldSchema(name="text", dtype=DataType.VARCHAR, max_length=10000),
    FieldSchema(name="embedding", dtype=DataType.FLOAT_VECTOR, dim=dim)
]

schema = CollectionSchema(fields, "this collection is aimed to make text_rag_search")
print("create colloction ok!")
coll = Collection(collection_name, schema,consistency_level="Eventually",shards_num=1)#这里设置最终一致性，因为我认为构建完数据库之后，更新并不是频繁地
