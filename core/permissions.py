from django.contrib.auth.decorators import user_passes_test

def in_group(group_name: str):
    def check(user):
        return user.is_authenticated and (user.is_superuser or user.groups.filter(name=group_name).exists())
    return user_passes_test(check)

admin_required = in_group("ADMINISTRATEURS")
