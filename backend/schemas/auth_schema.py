from pydantic import BaseModel


class UserCreate(BaseModel):

    full_name: str
    email: str
    password: str
    role: str



class UserLogin(BaseModel):

    email: str
    password: str



class Token(BaseModel):

    access_token: str
    token_type: str
