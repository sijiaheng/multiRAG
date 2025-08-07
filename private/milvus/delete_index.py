from pymilvus import Collection

# 连接到已经存在的 collection
collection = Collection('biology')


index_name = ''
# 删除指定的索引
# 如果不指定名字，则删除所有索引
collection.drop_index()

print("Index deleted successfully!")