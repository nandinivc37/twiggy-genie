from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


DietType = Literal["veg", "jain", "eggetarian", "nonveg"]


class UserRegister(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    city: str = Field(min_length=2, max_length=100)
    address: str | None = Field(default=None, max_length=500)
    diet: DietType = "nonveg"
    allergens: list[str] = Field(default_factory=list)
    budget: float = Field(default=500, gt=0)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    email: EmailStr
    city: str
    address: str | None
    diet: DietType
    allergens: list[str]
    budget: float


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class EvalTokenRequest(BaseModel):
    diet: DietType
    allergens: list[str] = Field(default_factory=list)
    city: str = Field(min_length=2, max_length=100)
    budget: float = Field(default=500, gt=0)

class UserAddressUpdate(BaseModel):
    address: str = Field(min_length=5, max_length=500)