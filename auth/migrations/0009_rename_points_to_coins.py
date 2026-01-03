# Generated manually

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("account", "0008_agent_account_name"),
    ]

    operations = [
        migrations.RenameField(
            model_name="agent",
            old_name="points",
            new_name="coins",
        ),
        migrations.RenameField(
            model_name="agentredemption",
            old_name="points_redeemed",
            new_name="coins_redeemed",
        ),
    ]

