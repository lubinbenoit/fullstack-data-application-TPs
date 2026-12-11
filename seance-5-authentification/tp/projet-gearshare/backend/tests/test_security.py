# backend/tests/test_security.py
"""Tests du hachage des mots de passe — ni base de données ni client HTTP requis."""
from app.core.security import ITERATIONS, hash_password, verify_password


def test_deux_hachages_du_meme_mot_de_passe_sont_differents():
    h1 = hash_password("s3cret!")
    h2 = hash_password("s3cret!")
    assert h1 != h2  # le sel est aléatoire à chaque appel


def test_bon_mot_de_passe_accepte():
    stored = hash_password("s3cret!")
    assert verify_password("s3cret!", stored) is True


def test_mauvais_mot_de_passe_refuse():
    stored = hash_password("s3cret!")
    assert verify_password("faux", stored) is False


def test_condensat_malforme_refuse_sans_exception():
    # le mot de passe de démonstration de la séance 4 vaut "x" en base
    assert verify_password("peu importe", "x") is False
    assert verify_password("peu importe", "") is False
    assert verify_password("peu importe", "pbkdf2_sha256$pas$un$condensat") is False


def test_condensat_autre_nombre_iterations_reste_verifiable():
    # même format que hash_password, mais avec un autre coût
    import hashlib
    import secrets

    salt = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", "s3cret!".encode(), salt, 150_000)
    stored = f"pbkdf2_sha256$150000${salt.hex()}${dk.hex()}"

    assert 150_000 != ITERATIONS  # on teste bien un coût différent
    assert verify_password("s3cret!", stored) is True
    assert verify_password("faux", stored) is False