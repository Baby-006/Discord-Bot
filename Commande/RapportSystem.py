import discord
from discord.ext import commands
from datetime import datetime
import json
import os
import random

class RapportSystem(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.interventions_data = self.load_data("interventions.json")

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
    async def rapport(self, ctx, *, details: str):
        """Créer un rapport d'intervention"""
        user_id = str(ctx.author.id)
        
        # Générer un numéro de rapport unique
        rapport_id = f"RPT-{datetime.now().strftime('%Y%m%d')}-{random.randint(1000, 9999)}"
        
        rapport = {
            "id": rapport_id,
            "auteur": ctx.author.name,
            "auteur_id": user_id,
            "details": details,
            "date": datetime.now().isoformat(),
            "statut": "ouvert"
        }
        
        if user_id not in self.interventions_data:
            self.interventions_data[user_id] = []
        
        self.interventions_data[user_id].append(rapport)
        self.save_data(self.interventions_data, "interventions.json")
        
        embed = discord.Embed(title="📝 RAPPORT D'INTERVENTION", color=0x0099ff)
        embed.add_field(name="📋 Numéro", value=rapport_id, inline=True)
        embed.add_field(name="👤 Agent", value=ctx.author.mention, inline=True)
        embed.add_field(name="📄 Détails", value=details[:200] + "..." if len(details) > 200 else details, inline=False)
        embed.set_footer(text=f"Rapport créé le {datetime.now().strftime('%d/%m/%Y à %H:%M')}")
        
        await ctx.send(embed=embed)

    @commands.command()
    async def rapports(self, ctx, membre: discord.Member = None):
        """Voir les rapports d'un membre"""
        membre = membre or ctx.author
        user_id = str(membre.id)
        
        if user_id not in self.interventions_data or not self.interventions_data[user_id]:
            await ctx.send(f"📭 {membre.mention} n'a aucun rapport d'intervention.")
            return
        
        rapports = self.interventions_data[user_id][-5:]  # 5 derniers rapports
        
        embed = discord.Embed(title=f"📋 Rapports - {membre}", color=0x0099ff)
        embed.add_field(name="👤 Agent", value=membre.mention, inline=True)
        embed.add_field(name="📊 Total", value=f"{len(self.interventions_data[user_id])} rapports", inline=True)
        
        for rapport in rapports:
            date_obj = datetime.fromisoformat(rapport['date'])
            embed.add_field(
                name=f"📄 {rapport['id']}",
                value=f"**Date:** {date_obj.strftime('%d/%m/%Y %H:%M')}\n**Statut:** {rapport['statut']}",
                inline=False
            )
        
        await ctx.send(embed=embed)

async def setup(bot):
    await bot.add_cog(RapportSystem(bot))