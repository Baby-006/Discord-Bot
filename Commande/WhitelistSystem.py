import discord
from discord.ext import commands
from datetime import datetime
import json
import os

class WhitelistSystem(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.whitelist_data = self.load_data("whitelist.json")
        
        # Rôles par défaut qui ont accès à toutes les commandes
        self.default_authorized_roles = []


    def load_data(self, filename):
        """Charger les données depuis un fichier JSON"""
        if os.path.exists(f"Commande/{filename}"):
            try:
                with open(f"Commande/{filename}", 'r') as f:
                    return json.load(f)
            except:
                return {}
        return {}

    def save_data(self, data, filename):
        """Sauvegarder les données dans un fichier JSON"""
        with open(f"Commande/{filename}", 'w') as f:
            json.dump(data, f, indent=4)

    async def check_whitelist(self, ctx):
        """Vérifier si l'utilisateur a accès aux commandes"""
        # Vérifier les rôles par défaut
        user_roles = [role.id for role in ctx.author.roles]
        has_authorized_role = any(role_id in user_roles for role_id in self.default_authorized_roles)
        
        if has_authorized_role:
            return True
        
        # Vérifier la whitelist manuelle
        user_id = str(ctx.author.id)
        if user_id in self.whitelist_data:
            return True
        
        return False

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def whitelist(self, ctx, membre: discord.Member):
        """Ajouter un membre à la whitelist"""
        user_id = str(membre.id)
        
        if user_id in self.whitelist_data:
            await ctx.send(f"❌ {membre.mention} est déjà dans la whitelist.")
            return
        
        self.whitelist_data[user_id] = {
            "added_by": ctx.author.name,
            "added_by_id": ctx.author.id,
            "added_date": datetime.now().isoformat(),
            "username": str(membre),
            "discord_id": user_id
        }
        
        self.save_data(self.whitelist_data, "whitelist.json")
        
        embed = discord.Embed(title="✅ WHITELIST AJOUTÉ", color=0x00ff00)
        embed.add_field(name="👤 Membre", value=membre.mention, inline=True)
        embed.add_field(name="🆔 ID Discord", value=user_id, inline=True)
        embed.add_field(name="🛡️ Ajouté par", value=ctx.author.mention, inline=True)
        embed.add_field(name="📅 Date", value=datetime.now().strftime('%d/%m/%Y à %H:%M'), inline=True)
        embed.set_footer(text="Le membre peut maintenant utiliser les commandes BCSO")
        
        await ctx.send(embed=embed)

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def unwhitelist(self, ctx, membre: discord.Member):
        """Retirer un membre de la whitelist"""
        user_id = str(membre.id)
        
        if user_id not in self.whitelist_data:
            await ctx.send(f"❌ {membre.mention} n'est pas dans la whitelist.")
            return
        
        membre_data = self.whitelist_data[user_id]
        del self.whitelist_data[user_id]
        self.save_data(self.whitelist_data, "whitelist.json")
        
        embed = discord.Embed(title="❌ WHITELIST RETIRÉ", color=0xff0000)
        embed.add_field(name="👤 Membre", value=membre.mention, inline=True)
        embed.add_field(name="🆔 ID Discord", value=user_id, inline=True)
        embed.add_field(name="🛡️ Retiré par", value=ctx.author.mention, inline=True)
        embed.add_field(name="📅 Ajouté le", value=datetime.fromisoformat(membre_data['added_date']).strftime('%d/%m/%Y'), inline=True)
        embed.add_field(name="👨‍💼 Ajouté par", value=membre_data['added_by'], inline=True)
        
        await ctx.send(embed=embed)

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def listwhitelist(self, ctx):
        """Voir la liste des membres whitelist"""
        if not self.whitelist_data:
            await ctx.send("📋 La whitelist est vide.")
            return
        
        embed = discord.Embed(title="📋 LISTE WHITELIST", color=0x0099ff)
        embed.description = f"**{len(self.whitelist_data)}** membre(s) dans la whitelist\n\n"
        
        for user_id, data in self.whitelist_data.items():
            try:
                member = ctx.guild.get_member(int(user_id))
                mention = member.mention if member else f"@{data['username']}"
            except:
                mention = f"@{data['username']}"
            
            date_obj = datetime.fromisoformat(data['added_date'])
            embed.description += f"• {mention} - Ajouté par **{data['added_by']}** le {date_obj.strftime('%d/%m/%Y')}\n"
        
        await ctx.send(embed=embed)

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def checkwhitelist(self, ctx, membre: discord.Member = None):
        """Vérifier si un membre est dans la whitelist"""
        membre = membre or ctx.author
        user_id = str(membre.id)
        
        # Vérifier les rôles par défaut
        user_roles = [role.id for role in membre.roles]
        has_authorized_role = any(role_id in user_roles for role_id in self.default_authorized_roles)
        
        in_whitelist = user_id in self.whitelist_data
        
        embed = discord.Embed(title="🔍 STATUT WHITELIST", color=0x0099ff)
        embed.add_field(name="👤 Membre", value=membre.mention, inline=True)
        embed.add_field(name="🆔 ID Discord", value=user_id, inline=True)
        
        if has_authorized_role:
            embed.add_field(name="🎯 Rôle autorisé", value="✅ OUI", inline=True)
            role_names = []
            for role_id in self.default_authorized_roles:
                if role_id in user_roles:
                    role = ctx.guild.get_role(role_id)
                    if role:
                        role_names.append(role.name)
            embed.add_field(name="📊 Rôles", value=", ".join(role_names) if role_names else "Aucun", inline=False)
        else:
            embed.add_field(name="🎯 Rôle autorisé", value="❌ NON", inline=True)
        
        if in_whitelist:
            data = self.whitelist_data[user_id]
            date_obj = datetime.fromisoformat(data['added_date'])
            embed.add_field(name="✅ Whitelist", value="✅ OUI", inline=True)
            embed.add_field(name="👨‍💼 Ajouté par", value=data['added_by'], inline=True)
            embed.add_field(name="📅 Date d'ajout", value=date_obj.strftime('%d/%m/%Y à %H:%M'), inline=True)
        else:
            embed.add_field(name="✅ Whitelist", value="❌ NON", inline=True)
        
        # Statut global
        if has_authorized_role or in_whitelist:
            embed.add_field(name="🚀 Accès aux commandes", value="✅ AUTORISÉ", inline=False)
        else:
            embed.add_field(name="🚀 Accès aux commandes", value="❌ REFUSÉ", inline=False)
        
        await ctx.send(embed=embed)

async def setup(bot):
    await bot.add_cog(WhitelistSystem(bot))