import os
from dotenv import load_dotenv
import discord
from discord.ext import commands, tasks
from datetime import datetime

# Charger .env
load_dotenv()

# Variables
GUILD_ID = int(os.getenv("GUILD_ID"))
EFFECTIF_CHANNEL_ID = int(os.getenv("EFFECTIF_CHANNEL_ID"))
Blaine_County_Sheriffs_office_ROLE_ID = int(os.getenv("BLAINE_ROLE_ID"))

# Rôles hiérarchie
role_config = os.getenv("ROLE_IDS")
ROLE_IDS = [
    (name.strip(), int(role_id.strip()))
    for name, role_id in (pair.split(":") for pair in role_config.split(","))
]


class Effectif(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.send_effectif.start()

    @commands.command()
    async def effectif(self, ctx):
        """Force la mise à jour manuelle"""
        await self.send_effectif_message(ctx.guild)

    @tasks.loop(minutes=5)
    async def send_effectif(self):
        await self.bot.wait_until_ready()
        guild = self.bot.get_guild(GUILD_ID)
        if guild:
            await self.send_effectif_message(guild)

    @send_effectif.before_loop
    async def before_send_effectif(self):
        await self.bot.wait_until_ready()

    async def send_effectif_message(self, guild):
        channel = self.bot.get_channel(EFFECTIF_CHANNEL_ID)
        if not channel:
            return

        # Supprimer ancien message
        async for message in channel.history(limit=20):
            if (
                message.author == self.bot.user
                and message.embeds
                and "Hiérarchie des rôles" in message.embeds[0].title
            ):
                await message.delete()

        # Construire l’embed
        paleto_role = guild.get_role(Blaine_County_Sheriffs_office_ROLE_ID)
        paleto_count = len(paleto_role.members) if paleto_role else 0
        paleto_mention = (
            paleto_role.mention if paleto_role else f"<@&{Blaine_County_Sheriffs_office_ROLE_ID}>"
        )

        desc = f"{paleto_mention} — `{paleto_count} membre{'s' if paleto_count != 1 else ''}`\n\n"
        for name, role_id in ROLE_IDS:
            role = guild.get_role(role_id)
            members = [member.mention for member in role.members] if role else []
            count = len(members)
            mention = role.mention if role else f"<@&{role_id}>"
            desc += f"{mention} — `{count} membre{'s' if count != 1 else ''}`\n"
            desc += ", ".join(members) if members else "Aucun membre."
            desc += "\n\n"

        embed = discord.Embed(
            title="Hiérarchie des rôles Blaine County Sheriffs office — Effectif",
            description=desc,
            color=discord.Color.gold(),
        )
        embed.set_footer(
            text=f"Mise à jour automatique toutes les 5 minutes • Aujourd’hui à {datetime.now().strftime('%H:%M')}"
        )

        await channel.send(embed=embed)


async def setup(bot):
    await bot.add_cog(Effectif(bot))
