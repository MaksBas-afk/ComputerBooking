from domain.repositories import UserRepository


class AuthService:

    def __init__(self, repository: UserRepository,
                 hash_password, verify_password):

        self.repository = repository
        self.hash_password = hash_password
        self.verify_password = verify_password

    def register(self, username, password, confirm_password):
        username = username.strip()

        if not 3 <= len(username) <= 32:
            return "invalid_username"

        if not 8 <= len(password) <= 128:
            return "invalid_password"

        if password != confirm_password:
            return "passwords_mismatch"

        if self.repository.find_by_username(username):
            return "username_exists"

        password_hash = self.hash_password(password)

        self.repository.create(
            username,
            password_hash,
            "student"
        )

        return "success"

    def login(self, username, password):
        user = self.repository.find_by_username(username)

        if user is None:
            return None

        if not self.verify_password(password, user.password_hash):
            return None

        return user