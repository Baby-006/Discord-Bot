import discord
from discord.ext import commands
from datetime import datetime
import json
import os
import random
import asyncio

class InvestigationSystem(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.data_dir = "Commande"
        os.makedirs(self.data_dir, exist_ok=True)
        self.dossiers_data = self.load_data("dossiers.json")
        self.required_role_id = 1337103589251878953  # ID du rôle requis

    def load_data(self, filename):
        filepath = os.path.join(self.data_dir, filename)
        if os.path.exists(filepath):
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError):
                return {}
        return {}

    def save_data(self, data, filename):
        filepath = os.path.join(self.data_dir, filename)
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=4, ensure_ascii=False)

    async def has_required_role(self, ctx):
        """Vérifie si l'utilisateur a le rôle requis"""
        role = ctx.guild.get_role(self.required_role_id)
        if not role:
            return False
        return role in ctx.author.roles

    @commands.command()
    async def casier(self, ctx, nom: str = None, *, details: str = None):
        """Créer un casier d'investigation (Rôle requis: 1337103589251878953)"""
        # Vérifier le rôle
        if not await self.has_required_role(ctx):
            await ctx.send("❌ Vous n'avez pas le rôle requis pour utiliser cette commande.")
            return
        
        # Vérifier les paramètres obligatoires
        if nom is None or details is None:
            await ctx.send("❌ Utilisation incorrecte. Format: `!casier <nom> <détails>`")
            return
        
        casier_id = f"CAS-{random.randint(10000, 99999)}"
        
        # Vérifier que l'ID est unique
        while casier_id in self.dossiers_data:
            casier_id = f"CAS-{random.randint(10000, 99999)}"
        
        casier = {
            "id": casier_id,
            "suspect": nom,
            "details": details,
            "createur": ctx.author.name,
            "createur_id": ctx.author.id,
            "date_creation": datetime.now().isoformat(),
            "statut": "ouvert",
            "notes": []
        }
        
        self.dossiers_data[casier_id] = casier
        self.save_data(self.dossiers_data, "dossiers.json")
        
        embed = discord.Embed(title="🔍 NOUVEAU CASIER", color=0x7289da)
        embed.add_field(name="📁 Numéro", value=casier_id, inline=True)
        embed.add_field(name="👤 Suspect", value=nom, inline=True)
        embed.add_field(name="🛡️ Créé par", value=ctx.author.mention, inline=True)
        embed.add_field(name="📝 Détails", value=details[:150] + "..." if len(details) > 150 else details, inline=False)
        embed.set_footer(text=f"Casier créé le {datetime.now().strftime('%d/%m/%Y à %H:%M')}")
        
        await ctx.send(embed=embed)

    @commands.command()
    async def consultcasier(self, ctx, casier_id: str = None):
        """Consulter un casier d'investigation (Rôle requis: 1337103589251878953)"""
        # Vérifier le rôle
        if not await self.has_required_role(ctx):
            await ctx.send("❌ Vous n'avez pas le rôle requis pour utiliser cette commande.")
            return
        
        # Vérifier les paramètres obligatoires
        if casier_id is None:
            await ctx.send("❌ Utilisation incorrecte. Format: `!consultcasier <ID_du_casier>`")
            return
        
        casier_id = casier_id.upper()
        casier = self.dossiers_data.get(casier_id)
        
        if not casier:
            await ctx.send("❌ Casier introuvable.")
            return
        
        date_creation = datetime.fromisoformat(casier['date_creation'])
        
        embed = discord.Embed(title=f"🔍 CASIER {casier_id}", color=0x7289da)
        embed.add_field(name="👤 Suspect", value=casier['suspect'], inline=True)
        embed.add_field(name="📊 Statut", value=casier['statut'], inline=True)
        embed.add_field(name="🛡️ Créé par", value=casier['createur'], inline=True)
        embed.add_field(name="📅 Date création", value=date_creation.strftime('%d/%m/%Y à %H:%M'), inline=True)
        embed.add_field(name="📝 Détails", value=casier['details'], inline=False)
        
        # Afficher les notes si elles existent
        if casier.get('notes'):
            notes_text = "\n".join([f"• {note}" for note in casier['notes'][-5:]])  # Afficher les 5 dernières notes
            if len(casier['notes']) > 5:
                notes_text += f"\n\n... et {len(casier['notes']) - 5} notes supplémentaires"
            embed.add_field(name="📋 Notes récentes", value=notes_text, inline=False)
        
        await ctx.send(embed=embed)

    @commands.command()
    async def casiers(self, ctx, statut: str = None):
        """Lister les casiers (Rôle requis: 1337103589251878953)"""
        # Vérifier le rôle
        if not await self.has_required_role(ctx):
            await ctx.send("❌ Vous n'avez pas le rôle requis pour utiliser cette commande.")
            return
        
        if not self.dossiers_data:
            await ctx.send("📁 Aucun casier d'investigation.")
            return
        
        embed = discord.Embed(title="📁 LISTE DES CASIERS", color=0x7289da)
        
        if statut:
            casiers_filtres = {k: v for k, v in self.dossiers_data.items() if v['statut'].lower() == statut.lower()}
            if not casiers_filtres:
                await ctx.send(f"❌ Aucun casier avec le statut '{statut}'.")
                return
            embed.title = f"📁 CASIERS - {statut.upper()}"
        else:
            casiers_filtres = self.dossiers_data
        
        for casier_id, casier in list(casiers_filtres.items())[:10]:  # Limiter à 10 résultats
            date_creation = datetime.fromisoformat(casier['date_creation'])
            embed.add_field(
                name=f"{casier_id} - {casier['suspect']}",
                value=f"**Statut:** {casier['statut']}\n**Créé le:** {date_creation.strftime('%d/%m/%Y')}\n**Par:** {casier['createur']}",
                inline=False
            )
        
        if len(casiers_filtres) > 10:
            embed.set_footer(text=f"Affichage de 10 sur {len(casiers_filtres)} casiers")
        
        await ctx.send(embed=embed)

    @commands.command()
    async def statutcasier(self, ctx, casier_id: str = None, nouveau_statut: str = None):
        """Modifier le statut d'un casier (Rôle requis: 1337103589251878953)"""
        # Vérifier le rôle
        if not await self.has_required_role(ctx):
            await ctx.send("❌ Vous n'avez pas le rôle requis pour utiliser cette commande.")
            return
        
        # Vérifier les paramètres obligatoires
        if casier_id is None or nouveau_statut is None:
            await ctx.send("❌ Utilisation incorrecte. Format: `!statutcasier <ID_du_casier> <nouveau_statut>`")
            return
        
        casier_id = casier_id.upper()
        casier = self.dossiers_data.get(casier_id)
        
        if not casier:
            await ctx.send("❌ Casier introuvable.")
            return
        
        ancien_statut = casier['statut']
        casier['statut'] = nouveau_statut
        self.dossiers_data[casier_id] = casier
        self.save_data(self.dossiers_data, "dossiers.json")
        
        embed = discord.Embed(title="📝 STATUT MODIFIÉ", color=0x7289da)
        embed.add_field(name="📁 Casier", value=casier_id, inline=True)
        embed.add_field(name="👤 Suspect", value=casier['suspect'], inline=True)
        embed.add_field(name="🔄 Statut", value=f"{ancien_statut} → {nouveau_statut}", inline=True)
        embed.add_field(name="👤 Modifié par", value=ctx.author.mention, inline=True)
        
        await ctx.send(embed=embed)

    @commands.command()
    async def notecasier(self, ctx, casier_id: str = None, *, note: str = None):
        """Ajouter une note à un casier (Rôle requis: 1337103589251878953)"""
        # Vérifier le rôle
        if not await self.has_required_role(ctx):
            await ctx.send("❌ Vous n'avez pas le rôle requis pour utiliser cette commande.")
            return
        
        # Vérifier les paramètres obligatoires
        if casier_id is None or note is None:
            await ctx.send("❌ Utilisation incorrecte. Format: `!notecasier <ID_du_casier> <note>`")
            return
        
        casier_id = casier_id.upper()
        casier = self.dossiers_data.get(casier_id)
        
        if not casier:
            await ctx.send("❌ Casier introuvable.")
            return
        
        # Initialiser la liste de notes si elle n'existe pas
        if 'notes' not in casier:
            casier['notes'] = []
        
        # Ajouter la note avec timestamp
        note_complete = f"{datetime.now().strftime('%d/%m/%Y %H:%M')} - {ctx.author.name}: {note}"
        casier['notes'].append(note_complete)
        
        self.dossiers_data[casier_id] = casier
        self.save_data(self.dossiers_data, "dossiers.json")
        
        embed = discord.Embed(title="📋 NOTE AJOUTÉE", color=0x7289da)
        embed.add_field(name="📁 Casier", value=casier_id, inline=True)
        embed.add_field(name="👤 Suspect", value=casier['suspect'], inline=True)
        embed.add_field(name="📝 Note", value=note[:100] + "..." if len(note) > 100 else note, inline=False)
        
        await ctx.send(embed=embed)

    @commands.command()
    async def recherche(self, ctx, *, terme: str = None):
        """Rechercher un terme dans tous les casiers (Rôle requis: 1337103589251878953)"""
        # Vérifier le rôle
        if not await self.has_required_role(ctx):
            await ctx.send("❌ Vous n'avez pas le rôle requis pour utiliser cette commande.")
            return
        
        # Vérifier les paramètres obligatoires
        if terme is None:
            await ctx.send("❌ Utilisation incorrecte. Format: `!recherche <terme>`")
            return
        
        if not self.dossiers_data:
            await ctx.send("📁 Aucun casier d'investigation.")
            return
        
        resultats = {}
        
        for casier_id, casier in self.dossiers_data.items():
            # Recherche dans le nom du suspect
            if terme.lower() in casier['suspect'].lower():
                resultats[casier_id] = casier
                continue
                
            # Recherche dans les détails
            if terme.lower() in casier['details'].lower():
                resultats[casier_id] = casier
                continue
                
            # Recherche dans les notes
            if 'notes' in casier:
                for note in casier['notes']:
                    if terme.lower() in note.lower():
                        resultats[casier_id] = casier
                        break
        
        if not resultats:
            await ctx.send(f"❌ Aucun résultat trouvé pour '{terme}'.")
            return
        
        embed = discord.Embed(title=f"🔍 RÉSULTATS RECHERCHE: '{terme}'", color=0x7289da)
        
        for casier_id, casier in list(resultats.items())[:5]:  # Limiter à 5 résultats
            date_creation = datetime.fromisoformat(casier['date_creation'])
            embed.add_field(
                name=f"{casier_id} - {casier['suspect']}",
                value=f"**Statut:** {casier['statut']}\n**Créé le:** {date_creation.strftime('%d/%m/%Y')}\n**Par:** {casier['createur']}",
                inline=False
            )
        
        if len(resultats) > 5:
            embed.set_footer(text=f"Affichage de 5 sur {len(resultats)} résultats. Affinez votre recherche.")
        
        await ctx.send(embed=embed)

async def setup(bot):
    await bot.add_cog(InvestigationSystem(bot))