from dataclasses import dataclass, field


@dataclass
class Member:
    member_id: int
    name: str
    loans: list = field(default_factory=list)


MAX_LOANS = 3


def can_borrow(member):
    return len(member.loans) < MAX_LOANS
