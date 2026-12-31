import asyncio
from uuid import uuid4
from datetime import datetime, timezone
from app.config.database import users_collection

class UserRepository:

    async def create_user(self,name,email,password_hash):
        user = {
            "_id": str(uuid4()),
            "name": name,
            "email": email.lower(),
            "password_hash": password_hash,
            "created_at": datetime.now(timezone.utc)
        }
        await users_collection.insert_one(user)
        return user


    async def find_by_email(self, email):
        return await users_collection.find_one({
            "email": email.lower()
        })


    async def find_by_id(self, user_id):
        return await users_collection.find_one({
            "_id": user_id
        })

user_repository = UserRepository()