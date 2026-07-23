from app.api.deps import ROLE_WEIGHT
from app.models import Role


def test_role_hierarchy_is_monotonic():
    assert ROLE_WEIGHT[Role.OWNER] > ROLE_WEIGHT[Role.ADMIN] > ROLE_WEIGHT[Role.MANAGER]
    assert ROLE_WEIGHT[Role.REVIEWER] > ROLE_WEIGHT[Role.ANNOTATOR] > ROLE_WEIGHT[Role.VIEWER]
