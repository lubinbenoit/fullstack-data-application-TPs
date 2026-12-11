# app/services/auth.py
from app.core.exceptions import EmailDejaUtilise
from app.core.security import hash_password
from app.models.user import User
from app.repositories.user import UserRepository
from app.schemas.user import UserCreate
from app.core.security import hash_password, verify_password

class AuthService:
    def __init__(self, db) -> None:
        self.users = UserRepository(db)

    def register(self, data: UserCreate) -> User:
        if self.users.get_by_email(data.email) is not None:
            raise EmailDejaUtilise(f"cet email est déjà utilisé : {data.email}")
        user = User(
            email=data.email,
            password_hash=hash_password(data.password),  # on ne stocke JAMAIS le mot de passe en clair
            display_name=data.display_name,
        )
        return self.users.add(user)

    def authenticate(self, *, email: str, password: str) -> User | None:
        user = self.users.get_by_email(email)
        if user is None or not verify_password(password, user.password_hash):
            return None
        return user
    
    