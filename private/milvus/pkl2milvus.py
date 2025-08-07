#读取pkl，将数据写入milvus中
from pymilvus import Collection, CollectionSchema, FieldSchema, DataType, utility
from pymilvus import connections
import os
import pickle

#pkl存放位置
pkl_path = "./data/milvus_pkl/test"

#与milvus建立链接
collection_name = "knowledge_test"
host = "10.1.48.95"#填写你部署的milvus的地址,这里我是部署在了本地
port = 19530#milvus的端口
username = ""
password = ""
dim = 1024

print("start connecting to Milvus")
connections.connect("default", host=host,port=port,user=username,password=password)

#指定要操作的collection名字
collection = Collection(collection_name)

def upload_milvus(pkl_path):
    for filename in os.listdir(pkl_path):#查看pkl文件夹中的所有文件
        if filename.endswith(".pkl"):
            now_pkl_path = os.path.join(pkl_path, filename)
            #读取now_pkl_path指定的pkl文件，对其操作
            # 读取 pkl 文件
            with open(now_pkl_path, 'rb') as f:
                data = pickle.load(f)
            
            # 准备插入到 Milvus 的数据
            filenames = []
            nums = []
            texts = []
            embeddings = []
            
            for row in data:
                filenames.append(row['filename'])
                nums.append(row['num'])
                texts.append(row['text'])
                embeddings.append(row['embedding'])

            #插入数据到milvus
            collection.insert([filenames, nums, texts,embeddings])
            print(f"Inserted data from {filename} into Milvus.")

    
    #最后要记得flush,保证数据不丢失
    collection.flush()
    print("flush is successful!!!!")

upload_milvus(pkl_path)
