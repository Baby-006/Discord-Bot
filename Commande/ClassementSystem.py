import discord
from discord.ext import commands
from datetime import datetime
import json
import os

class ClassementSystem(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.service_data = self.load_data("service_data.json")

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
    async def classement(self, ctx):
        """Afficher le classement des membres par temps de service"""
        # VÉRIFICATION WHITELIST
        whitelist_cog = self.bot.get_cog('WhitelistSystem')
        if whitelist_cog and not await whitelist_cog.check_whitelist(ctx):
            await ctx.send("❌ Vous n'avez pas la permission d'utiliser cette commande.")
            return
        
        if not self.service_data:
            await ctx.send("📊 Aucune donnée de service disponible.")
            return
        
        # Trier par temps de service (secondes)
        sorted_members = sorted(
            self.service_data.items(),
            key=lambda x: x[1]["total_secondes"],
            reverse=True
        )[:10]  # Top 10
        
        embed = discord.Embed(
            title="🏆 CLASSEMENT TEMPS DE SERVICE", 
            color=0xffd700,
            description=f"Top 10 des membres avec le plus d'heures de service\n\n"
        )
        
        for i, (user_id, data) in enumerate(sorted_members, 1):
            # Convertir secondes en heures et minutes
            total_secondes = data["total_secondes"]
            heures = int(total_secondes // 3600)
            minutes = int((total_secondes % 3600) // 60)
            
            try:
                member = ctx.guild.get_member(int(user_id))
                mention = member.mention if member else data.get("membre_nom", f"Ancien membre ({user_id})")
            except:
                mention = data.get("membre_nom", f"Membre ({user_id})")
            
            embed.description += f"**{i}. {mention}** - `{heures}h {minutes}min`\n"
        
        embed.set_footer(text=f"Mis à jour le {datetime.now().strftime('%d/%m/%Y à %H:%M')}")
        await ctx.send(embed=embed)

    @commands.command()
    async def profil(self, ctx, membre: discord.Member = None):
        """Voir le profil détaillé d'un membre"""
        # VÉRIFICATION WHITELIST
        whitelist_cog = self.bot.get_cog('WhitelistSystem')
        if whitelist_cog and not await whitelist_cog.check_whitelist(ctx):
            await ctx.send("❌ Vous n'avez pas la permission d'utiliser cette commande.")
            return
        
        membre = membre or ctx.author
        user_id = str(membre.id)
        
        service_info = self.service_data.get(user_id, {})
        total_secondes = service_info.get("total_secondes", 0)
        
        # Convertir en heures et minutes
        heures = int(total_secondes // 3600)
        minutes = int((total_secondes % 3600) // 60)
        
        # Vérifier si en service
        patrouille_cog = self.bot.get_cog('PatrouilleSystem')
        en_service = False
        if patrouille_cog:
            en_service = user_id in patrouille_cog.patrouilles_data
        
        embed = discord.Embed(title=f"📊 PROFIL - {membre}", color=0x0099ff)
        embed.add_field(name="👤 Membre", value=membre.mention, inline=True)
        
        if en_service:
            embed.add_field(name="🚦 Statut", value="🟢 EN SERVICE", inline=True)
        else:
            embed.add_field(name="🚦 Statut", value="🔴 HORS SERVICE", inline=True)
        
        embed.add_field(name="⏰ Service total", value=f"{heures}h {minutes}min", inline=True)
        
        # Calculer le rang
        if self.service_data:
            sorted_times = sorted([data["total_secondes"] for data in self.service_data.values()], reverse=True)
            rang = sorted_times.index(total_secondes) + 1 if total_secondes in sorted_times else "N/A"
        else:
            rang = "N/A"
        
        embed.add_field(name="🏆 Rang", value=f"{rang}/{len(self.service_data)}", inline=True)
        
        if "dernier_service" in service_info:
            dernier = datetime.fromisoformat(service_info["dernier_service"])
            embed.add_field(name="📅 Dernier service", value=dernier.strftime('%d/%m/%Y %H:%M'), inline=True)
        
        await ctx.send(embed=embed)

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def restclassement(self, ctx):
        """Réinitialiser complètement le classement"""
        # VÉRIFICATION WHITELIST
        whitelist_cog = self.bot.get_cog('WhitelistSystem')
        if whitelist_cog and not await whitelist_cog.check_whitelist(ctx):
            await ctx.send("❌ Vous n'avez pas la permission d'utiliser cette commande.")
            return
        
        # Demander confirmation
        embed = discord.Embed(
            title="⚠️ RÉINITIALISATION DU CLASSEMENT",
            description="Êtes-vous sûr de vouloir **réinitialiser complètement** le classement?\n\n"
                       "Cette action supprimera **toutes les données** de temps de service!\n"
                       "Répondez avec `✅` pour confirmer ou `❌` pour annuler.",
            color=0xff0000
        )
        embed.set_footer(text="Cette action est irréversible!")
        msg = await ctx.send(embed=embed)
        
        # Ajouter les réactions
        await msg.add_reaction("✅")
        await msg.add_reaction("❌")
        
        # Attendre la réponse
        def check(reaction, user):
            return user == ctx.author and str(reaction.emoji) in ["✅", "❌"] and reaction.message.id == msg.id
        
        try:
            reaction, user = await self.bot.wait_for('reaction_add', timeout=30.0, check=check)
            
            if str(reaction.emoji) == "✅":
                # Sauvegarder une copie de sauvegarde
                backup_data = self.service_data.copy()
                with open(f"Commande/service_data_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json", 'w') as f:
                    json.dump(backup_data, f, indent=4)
                
                # Réinitialiser les données
                self.service_data = {}
                self.save_data(self.service_data, "service_data.json")
                
                embed = discord.Embed(
                    title="✅ CLASSEMENT RÉINITIALISÉ",
                    description="Toutes les données de classement ont été supprimées.\n"
                               f"Une sauvegarde a été créée: `service_data_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json`",
                    color=0x00ff00
                )
                await ctx.send(embed=embed)
                
            else:
                await ctx.send("❌ Réinitialisation annulée.")
                
        except asyncio.TimeoutError:
            await ctx.send("⏰ Temps écoulé. Réinitialisation annulée.")

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def addxp(self, ctx, membre: discord.Member, xp: int):
        """Ajouter manuellement de l'XP à un membre"""
        # VÉRIFICATION WHITELIST
        whitelist_cog = self.bot.get_cog('WhitelistSystem')
        if whitelist_cog and not await whitelist_cog.check_whitelist(ctx):
            await ctx.send("❌ Vous n'avez pas la permission d'utiliser cette commande.")
            return
        
        # Convertir XP en secondes (1 XP = 1 heure = 3600 secondes)
        secondes_ajoutees = xp * 3600
        
        if str(membre.id) not in self.service_data:
            self.service_data[str(membre.id)] = {
                "total_secondes": 0,
                "membre_nom": str(membre),
                "dernier_service": datetime.now().isoformat()
            }
        
        self.service_data[str(membre.id)]["total_secondes"] += secondes_ajoutees
        self.save_data(self.service_data, "service_data.json")
        
        total_secondes = self.service_data[str(membre.id)]["total_secondes"]
        heures_total = int(total_secondes // 3600)
        minutes_total = int((total_secondes % 3600) // 60)
        
        embed = discord.Embed(title="⭐ TEMPS AJOUTÉ", color=0x00ff00)
        embed.add_field(name="👤 Membre", value=membre.mention, inline=True)
        embed.add_field(name="⏰ Temps ajouté", value=f"+{xp}h", inline=True)
        embed.add_field(name="⏰ Total", value=f"{heures_total}h {minutes_total}min", inline=True)
        
        await ctx.send(embed=embed)

async def setup(bot):
    await bot.add_cog(ClassementSystem(bot))