#milvus的机制是，搜索以及查看数据之前，必须先为collection创建一个索引，这个代码即为创建索引的代码
#这个代码用于创建索引
from pymilvus import (
    connections,
    FieldSchema, CollectionSchema, DataType,
    Collection,
)
from pymilvus import connections

#链接到milvus
connections.connect("default", host="10.6.8.115", port="19530")
#指定collect的名字
collection_name = 'k12'
#指定要在哪个field创建索引
field_name="embedding"

#获取表
collection = Collection(collection_name)

# #指定索引的属性,hnsw索引
# index_params = {
#     "index_type": "HNSW",
#     "metric_type": "COSINE",
#     "params": {
#         "M": 16,
#         "efConstruction": 200
#     }
# }
# #创建索引
# collection.create_index(
#   field_name=field_name,
#   index_params=index_params,
#   index_name=field_name+'_idx'
# )

#删除索引的代码
# collection.drop_index(field_name = 'embeddings')



##flat索引，进行暴力搜索
# index_params = {

#     "index_type": "FLAT",

#     "metric_type": "COSINE",

#     "params": {}

# }


# collection.create_index(

#   field_name="embedding",

#   index_params=index_params,

#   index_name=field_name+'_idx'

# )


# IVF_FLAT,是聚类加暴力，近似knn
index_params = {

    "index_type": "IVF_FLAT",

    "metric_type": "COSINE",

    "params": {

        "nlist": 50

    }

}


collection.create_index(

  field_name="embedding",

  index_params=index_params,

  index_name=field_name+'_idx'

)