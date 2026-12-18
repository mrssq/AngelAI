from unittest.mock import patch

import pytest

from angel.adapters import Enrollment, Guest
from angel.catalog import Problem


@pytest.mark.parametrize("uid,authorized", [("other", True), ("local-id", False)])
def test_guest_refusal(uid, authorized):
    with patch("subprocess.run") as call, pytest.raises(Problem, match="enrollment"):
        Guest(
            Enrollment(
                uuid=uid, computer="LAB", snapshot="checkpoint", authorized=authorized
            )
        )
    call.assert_not_called()
