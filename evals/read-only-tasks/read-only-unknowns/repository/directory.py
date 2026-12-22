"""Directory snapshot for the fixture organization."""

MEMBERS = {
    "alpha": "lead",
    "beta": "member",
}


def role_of(name):
    return MEMBERS[name]
