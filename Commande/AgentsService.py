import os
from dotenv import load_dotenv
import discord
from discord.ext import commands, tasks
from datetime import datetime

# Charger .env
load_dotenv()

# Variables
GUILD_ID = int(os.getenv("GUILD_ID"))
SPECIAL_CHANNEL_ID = int(os.getenv("SPECIAL_CHANNEL_ID"))
SPECIAL_ROLE_ID = int(os.getenv("SPECIAL_ROLE_ID"))


class AgentsService(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.send_agents.start()

    @commands.command()
    async def agents(self, ctx):
        """Force la mise à jour manuelle"""
        # VÉRIFICATION WHITELIST
        whitelist_cog = self.bot.get_cog('WhitelistSystem')
        if whitelist_cog and not await whitelist_cog.check_whitelist(ctx):
            await ctx.send("❌ Vous n'avez pas la permission d'utiliser cette commande.")
            return
        
        await self.send_agents_message(ctx.guild)
        await ctx.send("✅ Liste des agents mise à jour !")

    @tasks.loop(minutes=5)
    async def send_agents(self):
        await self.bot.wait_until_ready()
        guild = self.bot.get_guild(GUILD_ID)
        if guild:
            await self.send_agents_message(guild)

    @send_agents.before_loop
    async def before_send_agents(self):
        await self.bot.wait_until_ready()

    async def send_agents_message(self, guild):
        channel = self.bot.get_channel(SPECIAL_CHANNEL_ID)
        if not channel:
            return

        # Supprimer ancien message
        async for message in channel.history(limit=20):
            if (
                message.author == self.bot.user
                and message.embeds
                and "👮‍♂️ Agents en Service" in message.embeds[0].title
            ):
                await message.delete()

        # Récupérer rôle spécial
        special_role = guild.get_role(SPECIAL_ROLE_ID)
        if special_role:
            members = [member.mention for member in special_role.members]
            count = len(members)

            desc = f"**Total agents en service :** `{count}`\n\n"
            desc += ", ".join(members) if members else "🚫 Aucun agent en service actuellement."

            embed = discord.Embed(
                title="👮‍♂️ Agents en Service",
                description=desc,
                color=discord.Color.blue(),
            )
            embed.set_footer(
                text=f"Mise à jour automatique toutes les 5 minutes • Aujourd'hui à {datetime.now().strftime('%H:%M')}"
            )

            await channel.send(embed=embed)


async def setup(bot):
    await bot.add_cog(AgentsService(bot))