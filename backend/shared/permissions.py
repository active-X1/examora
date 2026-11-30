from rest_framework.permissions import BasePermission


def staff_perm(codename: str):
    """Backend-enforced staff permission, e.g. staff_perm("question_bank.publish_question").

    Staff status alone is not enough: the editor must hold the specific permission,
    so not every staff member is a superuser.
    """

    class _StaffPerm(BasePermission):
        message = "You do not have permission to perform this action."

        def has_permission(self, request, view):
            user = request.user
            return bool(
                user and user.is_authenticated and user.is_active and user.is_staff and user.has_perm(codename)
            )

    _StaffPerm.__name__ = f"StaffPerm_{codename.replace('.', '_')}"
    return _StaffPerm
