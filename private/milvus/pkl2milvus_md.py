#读取pkl，将数据写入milvus中
from pymilvus import Collection, CollectionSchema, FieldSchema, DataType, utility
from pymilvus import connections
import os
import pickle
from tqdm import tqdm


#pkl存放位置
pkl_path = "./data/milvus_pkl/Biology"

#与milvus建立链接
collection_name = "biology"
host = "10.6.8.115"#填写你部署的milvus的地址,这里我是部署在了本地
port = 19530#milvus的端口
username = ""
password = ""
dim = 1024

print("start connecting to Milvus")
connections.connect("default", host=host,port=port,user=username,password=password)

#指定要操作的collection名字
collection = Collection(collection_name)

def upload_milvus(pkl_path):
    # 获取所有 pkl 文件
    pkl_files = [filename for filename in os.listdir(pkl_path) if filename.endswith(".pkl")] 
    for filename in tqdm(pkl_files, desc="Uploading to milvus", unit="file"):
        now_pkl_path = os.path.join(pkl_path, filename)
        #读取now_pkl_path指定的pkl文件，对其操作
        # 读取 pkl 文件
        with open(now_pkl_path, 'rb') as f:
            data = pickle.load(f)

            #插入数据到milvus
            collection.insert([[data['filename']],[data['num']], [data['text']],[data['embedding']]])
            del data  # 删除 data 变量，帮助释放内存

    
    #最后要记得flush,保证数据不丢失
    collection.flush()
    print("flush is successful!!!!")

upload_milvus(pkl_path)
