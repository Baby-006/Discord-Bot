import discord
from discord.ext import commands
import asyncio
import os
from dotenv import load_dotenv

# Charger le .env
load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN")

intents = discord.Intents.default()
intents.message_content = True
intents.members = True
intents.guilds = True

bot = commands.Bot(command_prefix="!", intents=intents)
bot.remove_command("help")

async def main():
    # Charger toutes les extensions dans Commande/
    for filename in os.listdir("./Commande"):
        if filename.endswith(".py") and filename != "__init__.py":
            try:
                await bot.load_extension(f"Commande.{filename[:-3]}")
                print(f"✅ Extension {filename} chargée")
            except Exception as e:
                print(f"❌ Erreur lors du chargement de {filename}: {e}")

    print("🚀 Toutes les extensions sont chargées, démarrage du bot...")
    await bot.start(TOKEN)

@bot.event
async def on_ready():
    print(f"✅ Bot connecté en tant que {bot.user}")
    print(f"🔗 Invite URL: https://discord.com/oauth2/authorize?client_id={bot.user.id}&scope=bot+applications.commands")

# Lancer le bot
asyncio.run(main())