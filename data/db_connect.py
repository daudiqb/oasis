"""
All interaction with MongoDB should be through this file!
We may be required to use a new database at any point.
"""
import os
from functools import wraps
from urllib.parse import quote_plus

import certifi
import pymongo as pm

LOCAL = "0"
CLOUD = "1"

SE_DB = 'seDB'

# MongoDB Atlas. Which cluster and account to use comes from the environment
# (MONGO_HOST, MONGO_USER, MONGO_PASSWD), so none of it is kept in the code.
CLOUD_PROTOCOL = 'mongodb+srv://'
CLOUD_PARAMS = '?retryWrites=true&w=majority'
CLOUD_SETTINGS = ('MONGO_HOST', 'MONGO_USER', 'MONGO_PASSWD')

client = None

MONGO_ID = '_id'


def connect_db():
    """
    This provides a uniform way to connect to the DB across all uses.
    Returns a mongo client object... maybe we shouldn't?
    Also set global client variable.
    We should probably either return a client OR set a
    client global.
    """
    global client
    if client is None:  # not connected yet!
        print('Setting client because it is None.')
        if os.environ.get('CLOUD_MONGO', LOCAL) == CLOUD:
            host, user, password = (os.environ.get(name)
                                    for name in CLOUD_SETTINGS)
            missing = [name for name, val
                       in zip(CLOUD_SETTINGS, (host, user, password))
                       if not val]
            if missing:
                raise ValueError('To use Mongo in the cloud, set these '
                                 + 'environment variables: '
                                 + ', '.join(missing))
            print('Connecting to Mongo in the cloud.')
            client = pm.MongoClient(
                f'{CLOUD_PROTOCOL}{quote_plus(user)}:{quote_plus(password)}'
                + f'@{host.strip("/")}/{CLOUD_PARAMS}',
                tlsCAFile=certifi.where())
        else:
            print("Connecting to Mongo locally.")
            client = pm.MongoClient()
    return client


def is_db_up():
    """
    Ping the DB: return True if it answers, False if it can't be reached.
    """
    try:
        connect_db().admin.command('ping')
        return True
    except pm.errors.PyMongoError:
        return False


def needs_db(fn):
    """
    Decorate any function that needs the database: if the DB is down,
    print a message and return None instead of calling the function;
    otherwise make sure we are connected, then call it.
    Every query module should use this one copy.
    """
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not is_db_up():
            print('Database is down.')
            return None
        connect_db()
        return fn(*args, **kwargs)
    return wrapper


def convert_mongo_id(doc: dict):
    if MONGO_ID in doc:
        # Convert mongo ID to a string so it works as JSON
        doc[MONGO_ID] = str(doc[MONGO_ID])


@needs_db
def create(collection, doc, db=SE_DB):
    """
    Insert a single doc into collection.
    """
    print(f'{db=}')
    return client[db][collection].insert_one(doc)


@needs_db
def read_one(collection, filt, db=SE_DB):
    """
    Find with a filter and return on the first doc found.
    Return None if not found.
    """
    for doc in client[db][collection].find(filt):
        convert_mongo_id(doc)
        return doc


@needs_db
def delete(collection: str, filt: dict, db=SE_DB):
    """
    Find with a filter and return on the first doc found.
    """
    print(f'{filt=}')
    del_result = client[db][collection].delete_one(filt)
    return del_result.deleted_count


@needs_db
def update(collection, filters, update_dict, db=SE_DB):
    return client[db][collection].update_one(filters, {'$set': update_dict})


@needs_db
def read(collection, db=SE_DB, no_id=True) -> list:
    """
    Returns a list from the db.
    """
    ret = []
    for doc in client[db][collection].find():
        if no_id:
            del doc[MONGO_ID]
        else:
            convert_mongo_id(doc)
        ret.append(doc)
    return ret


def read_dict(collection, key, db=SE_DB, no_id=True) -> dict:
    recs = read(collection, db=db, no_id=no_id)
    recs_as_dict = {}
    for rec in recs:
        recs_as_dict[rec[key]] = rec
    return recs_as_dict


@needs_db
def fetch_all_as_dict(key, collection, db=SE_DB):
    ret = {}
    for doc in client[db][collection].find():
        del doc[MONGO_ID]
        ret[doc[key]] = doc
    return ret
