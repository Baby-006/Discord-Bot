import discord
from discord.ext import commands
from datetime import datetime
import json
import os

class AvertissementSystem(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.avertissements_data = self.load_data("avertissements.json")
        self.required_role_id = 1337103589251878953  # ID du rôle requis pour !warn

    def load_data(self, filename):
        if os.path.exists(f"Commande/{filename}"):
            try:
                with open(f"Commande/{filename}", 'r') as f:
                    return json.load(f)
            except:
                return {}
        return {}

    def save_data(self, data, filename):
        with open(f"Commande/{filename}", 'w') as f:
            json.dump(data, f, indent=4)

    @commands.command()
    @commands.has_permissions(manage_messages=True)
    async def avertir(self, ctx, membre: discord.Member, *, raison: str):
        """Donner un avertissement à un membre"""
        # VÉRIFICATION WHITELIST
        whitelist_cog = self.bot.get_cog('WhitelistSystem')
        if whitelist_cog and not await whitelist_cog.check_whitelist(ctx):
            await ctx.send("❌ Vous n'avez pas la permission d'utiliser cette commande.")
            return
        
        user_id = str(membre.id)
        
        if user_id not in self.avertissements_data:
            self.avertissements_data[user_id] = []
        
        avertissement = {
            "date": datetime.now().isoformat(),
            "raison": raison,
            "par": ctx.author.name,
            "par_id": ctx.author.id
        }
        
        self.avertissements_data[user_id].append(avertissement)
        self.save_data(self.avertissements_data, "avertissements.json")
        
        count = len(self.avertissements_data[user_id])
        
        embed = discord.Embed(title="⚠️ AVERTISSEMENT", color=0xff9900)
        embed.add_field(name="👤 Membre", value=membre.mention, inline=True)
        embed.add_field(name="🔢 Nombre", value=f"{count}/3", inline=True)
        embed.add_field(name="📝 Raison", value=raison, inline=False)
        embed.add_field(name="🛡️ Par", value=ctx.author.mention, inline=True)
        embed.set_footer(text=f"Averti le {datetime.now().strftime('%d/%m/%Y à %H:%M')}")
        
        await ctx.send(embed=embed)
        
        # Notification en MP
        try:
            embed_mp = discord.Embed(title="⚠️ Vous avez reçu un avertissement", color=0xff9900)
            embed_mp.add_field(name="Raison", value=raison, inline=False)
            embed_mp.add_field(name="Nombre d'avertissements", value=f"{count}/3", inline=True)
            embed_mp.add_field(name="Par", value=ctx.author.name, inline=True)
            await membre.send(embed_mp)
        except:
            pass
        
        # SIMPLE NOTIFICATION SANS SANCTION
        if count >= 3:
            await ctx.send(f"ℹ️ {membre.mention} a atteint 3 avertissements. Aucune sanction automatique n'est appliquée.")

    @commands.command()
    @commands.has_permissions(manage_messages=True)
    async def unwarn(self, ctx, membre: discord.Member, index: int = None):
        """Retirer un avertissement à un membre"""
        # VÉRIFICATION WHITELIST
        whitelist_cog = self.bot.get_cog('WhitelistSystem')
        if whitelist_cog and not await whitelist_cog.check_whitelist(ctx):
            await ctx.send("❌ Vous n'avez pas la permission d'utiliser cette commande.")
            return
        
        user_id = str(membre.id)
        
        if user_id not in self.avertissements_data or not self.avertissements_data[user_id]:
            await ctx.send(f"❌ {membre.mention} n'a aucun avertissement à retirer.")
            return
        
        if index is None:
            # Retirer le dernier avertissement
            avertissement_retire = self.avertissements_data[user_id].pop()
        else:
            # Vérifier l'index
            if index < 1 or index > len(self.avertissements_data[user_id]):
                await ctx.send(f"❌ Index invalide. Veuillez choisir entre 1 et {len(self.avertissements_data[user_id])}.")
                return
            # Retirer l'avertissement à l'index spécifié (index-1 car la liste commence à 0)
            avertissement_retire = self.avertissements_data[user_id].pop(index-1)
        
        # Si plus d'avertissements, supprimer l'entrée
        if not self.avertissements_data[user_id]:
            del self.avertissements_data[user_id]
        
        self.save_data(self.avertissements_data, "avertissements.json")
        
        date_obj = datetime.fromisoformat(avertissement_retire['date'])
        embed = discord.Embed(title="✅ AVERTISSEMENT RETIRÉ", color=0x00ff00)
        embed.add_field(name="👤 Membre", value=membre.mention, inline=True)
        embed.add_field(name="📝 Raison", value=avertissement_retire['raison'], inline=False)
        embed.add_field(name="🛡️ Par", value=avertissement_retire['par'], inline=True)
        embed.add_field(name="📅 Date", value=date_obj.strftime('%d/%m/%Y %H:%M'), inline=True)
        embed.add_field(name="🔢 Avertissements restants", value=f"{len(self.avertissements_data.get(user_id, []))}/3", inline=True)
        
        await ctx.send(embed=embed)

    @commands.command()
    async def warn(self, ctx):
        """Voir ses propres avertissements"""
        # VÉRIFICATION DU RÔLE REQUIS
        required_role = ctx.guild.get_role(self.required_role_id)
        if not required_role:
            await ctx.send("❌ Rôle requis introuvable.")
            return
        
        if required_role not in ctx.author.roles:
            await ctx.send(f"❌ Vous devez avoir le rôle {required_role.name} pour utiliser cette commande.")
            return
        
        user_id = str(ctx.author.id)
        
        if user_id not in self.avertissements_data or not self.avertissements_data[user_id]:
            await ctx.send("✅ Vous n'avez aucun avertissement.")
            return
        
        avertissements = self.avertissements_data[user_id]
        
        embed = discord.Embed(title="📋 MES AVERTISSEMENTS", color=0xff9900)
        embed.add_field(name="👤 Membre", value=ctx.author.mention, inline=True)
        embed.add_field(name="🔢 Total", value=f"{len(avertissements)}/3", inline=True)
        
        for i, avert in enumerate(avertissements, 1):
            date_obj = datetime.fromisoformat(avert['date'])
            embed.add_field(
                name=f"⚠️ Avertissement #{i}",
                value=f"**Raison:** {avert['raison']}\n**Par:** {avert['par']}\n**Date:** {date_obj.strftime('%d/%m/%Y %H:%M')}",
                inline=False
            )
        
        await ctx.send(embed=embed)

    @commands.command()
    async def avertissements(self, ctx, membre: discord.Member = None):
        """Voir les avertissements d'un membre"""
        # VÉRIFICATION WHITELIST
        whitelist_cog = self.bot.get_cog('WhitelistSystem')
        if whitelist_cog and not await whitelist_cog.check_whitelist(ctx):
            await ctx.send("❌ Vous n'avez pas la permission d'utiliser cette commande.")
            return
        
        membre = membre or ctx.author
        user_id = str(membre.id)
        
        if user_id not in self.avertissements_data or not self.avertissements_data[user_id]:
            await ctx.send(f"✅ {membre.mention} n'a aucun avertissement.")
            return
        
        avertissements = self.avertissements_data[user_id]
        
        embed = discord.Embed(title=f"📋 Avertissements - {membre}", color=0xff9900)
        embed.add_field(name="👤 Membre", value=membre.mention, inline=True)
        embed.add_field(name="🔢 Total", value=f"{len(avertissements)}/3", inline=True)
        
        for i, avert in enumerate(avertissements[-5:], 1):
            date_obj = datetime.fromisoformat(avert['date'])
            embed.add_field(
                name=f"⚠️ Avertissement #{i}",
                value=f"**Raison:** {avert['raison']}\n**Par:** {avert['par']}\n**Date:** {date_obj.strftime('%d/%m/%Y %H:%M')}",
                inline=False
            )
        
        await ctx.send(embed=embed)

async def setup(bot):
    await bot.add_cog(AvertissementSystem(bot))