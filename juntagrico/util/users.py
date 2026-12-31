import random
import secrets
import string

from django.template.defaultfilters import slugify

# uppercase letters and digits without the easily confused 0/O and 1/I
PASSWORD_CHARS = ''.join(c for c in string.ascii_uppercase + string.digits if c not in '0O1I')


def make_username(firstname, lastname):
    firstname = slugify(firstname)[:10]
    lastname = slugify(lastname)[:10]
    seed = slugify(''.join(random.choices(string.ascii_uppercase + string.digits, k=10)))
    return ('%s_%s_%s' % (firstname, lastname, seed))[:30]


def make_password(size=12, chars=PASSWORD_CHARS):
    return ''.join(secrets.choice(chars) for _ in range(size))
