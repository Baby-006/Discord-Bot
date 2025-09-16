import discord
from discord.ext import commands
from datetime import datetime, timedelta
import json
import os
import asyncio

class PatrouilleSystem(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.patrouilles_data = self.load_data("patrouilles.json")
        self.service_data = self.load_data("service_data.json")
        self.service_role_id = 1337103592112394314  # ID du rôle de service à ajouter
        self.required_role_id = 1337103589251878953  # ID du rôle requis pour utiliser !prise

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
    async def prise(self, ctx):
        """Commencer son service (Rôle Député requis)"""
        # VÉRIFICATION DU RÔLE REQUIS SEULEMENT
        required_role = ctx.guild.get_role(self.required_role_id)
        if not required_role:
            await ctx.send("❌ Rôle requis introuvable.")
            return
        
        if required_role not in ctx.author.roles:
            await ctx.send(f"❌ Vous devez avoir le rôle {required_role.name} pour utiliser cette commande.")
            return
        
        user_id = str(ctx.author.id)
        
        if user_id in self.patrouilles_data:
            await ctx.send("❌ Vous êtes déjà en service!")
            return
        
        # Ajouter le rôle de service
        service_role = ctx.guild.get_role(self.service_role_id)
        if not service_role:
            await ctx.send("❌ Rôle de service introuvable.")
            return
        
        try:
            await ctx.author.add_roles(service_role)
        except:
            await ctx.send("❌ Impossible d'ajouter le rôle de service.")
            return
        
        # Démarrer le service
        self.patrouilles_data[user_id] = {
            "debut": datetime.now().isoformat(),
            "membre_nom": str(ctx.author),
            "statut": "en_service"
        }
        self.save_data(self.patrouilles_data, "patrouilles.json")
        
        embed = discord.Embed(title="🚓 PRISE DE SERVICE", color=0x00ff00)
        embed.add_field(name="👤 Agent", value=ctx.author.mention, inline=True)
        embed.add_field(name="🎯 Grade", value=required_role.name, inline=True)
        embed.add_field(name="⏰ Début", value=datetime.now().strftime('%H:%M:%S'), inline=True)
        embed.add_field(name="🔰 Rôle service", value=service_role.name, inline=True)
        embed.set_footer(text="Utilisez !fin pour terminer votre service")
        
        await ctx.send(embed=embed)

    @commands.command()
    async def fin(self, ctx):
        """Terminer son service"""
        # AUCUNE VÉRIFICATION WHITELIST - accessible à tous en service
        user_id = str(ctx.author.id)
        
        if user_id not in self.patrouilles_data:
            await ctx.send("❌ Vous n'êtes pas en service!")
            return
        
        # Retirer le rôle de service
        service_role = ctx.guild.get_role(self.service_role_id)
        if service_role:
            try:
                await ctx.author.remove_roles(service_role)
            except:
                await ctx.send("⚠️ Impossible de retirer le rôle de service, mais le service est terminé.")
        
        patrouille = self.patrouilles_data[user_id]
        del self.patrouilles_data[user_id]
        self.save_data(self.patrouilles_data, "patrouilles.json")
        
        # Calculer le temps de service
        debut = datetime.fromisoformat(patrouille["debut"])
        duree_reelle = (datetime.now() - debut).total_seconds()
        
        # Convertir en heures, minutes, secondes
        heures = int(duree_reelle // 3600)
        minutes = int((duree_reelle % 3600) // 60)
        secondes = int(duree_reelle % 60)
        
        # Ajouter au temps de service total
        if user_id not in self.service_data:
            self.service_data[user_id] = {
                "total_secondes": 0, 
                "membre_nom": str(ctx.author),
                "dernier_service": datetime.now().isoformat()
            }
        
        self.service_data[user_id]["total_secondes"] += duree_reelle
        self.service_data[user_id]["dernier_service"]: datetime.now().isoformat()
        self.save_data(self.service_data, "service_data.json")
        
        temps_total = self.service_data[user_id]["total_secondes"]
        total_heures = int(temps_total // 3600)
        total_minutes = int((temps_total % 3600) // 60)
        
        embed = discord.Embed(title="✅ FIN DE SERVICE", color=0x00ff00)
        embed.add_field(name="👤 Agent", value=ctx.author.mention, inline=True)
        embed.add_field(name="⏱️ Durée", value=f"{heures}h {minutes}min {secondes}s", inline=True)
        embed.add_field(name="⏰ Service total", value=f"{total_heures}h {total_minutes}min", inline=True)
        embed.add_field(name="🕐 Début", value=debut.strftime('%H:%M:%S'), inline=True)
        embed.add_field(name="🕐 Fin", value=datetime.now().strftime('%H:%M:%S'), inline=True)
        
        await ctx.send(embed=embed)

    @commands.command()
    async def service(self, ctx):
        """Voir toutes les personnes en service"""
        # VÉRIFICATION WHITELIST
        whitelist_cog = self.bot.get_cog('WhitelistSystem')
        if whitelist_cog and not await whitelist_cog.check_whitelist(ctx):
            await ctx.send("❌ Vous n'avez pas la permission d'utiliser cette commande.")
            return
        
        if not self.patrouilles_data:
            await ctx.send("🔴 Aucun agent en service actuellement.")
            return
        
        embed = discord.Embed(title="👮‍♂️ AGENTS EN SERVICE", color=0x00ff00)
        
        for user_id, data in self.patrouilles_data.items():
            try:
                member = ctx.guild.get_member(int(user_id))
                if member:
                    debut = datetime.fromisoformat(data["debut"])
                    duree_actuelle = (datetime.now() - debut).total_seconds()
                    h_actuelles = int(duree_actuelle // 3600)
                    m_actuelles = int((duree_actuelle % 3600) // 60)
                    
                    embed.add_field(
                        name=f"👤 {member.display_name}",
                        value=f"**Temps:** {h_actuelles}h {m_actuelles}min\n**Début:** {debut.strftime('%H:%M:%S')}\n**Mention:** {member.mention}",
                        inline=True
                    )
            except:
                continue
        
        embed.set_footer(text=f"Total: {len(self.patrouilles_data)} agent(s) en service")
        await ctx.send(embed=embed)

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def finservice(self, ctx, membre: discord.Member):
        """Forcer la fin de service d'un agent"""
        # VÉRIFICATION WHITELIST
        whitelist_cog = self.bot.get_cog('WhitelistSystem')
        if whitelist_cog and not await whitelist_cog.check_whitelist(ctx):
            await ctx.send("❌ Vous n'avez pas la permission d'utiliser cette commande.")
            return
        
        user_id = str(membre.id)
        
        if user_id not in self.patrouilles_data:
            await ctx.send(f"❌ {membre.mention} n'est pas en service!")
            return
        
        # Retirer le rôle de service
        service_role = ctx.guild.get_role(self.service_role_id)
        if service_role and service_role in membre.roles:
            try:
                await membre.remove_roles(service_role)
            except:
                await ctx.send("⚠️ Impossible de retirer le rôle de service, mais le service est terminé.")
        
        patrouille = self.patrouilles_data[user_id]
        del self.patrouilles_data[user_id]
        self.save_data(self.patrouilles_data, "patrouilles.json")
        
        # Calculer le temps de service
        debut = datetime.fromisoformat(patrouille["debut"])
        duree_reelle = (datetime.now() - debut).total_seconds()
        
        # Convertir en heures, minutes, secondes
        heures = int(duree_reelle // 3600)
        minutes = int((duree_reelle % 3600) // 60)
        secondes = int(duree_reelle % 60)
        
        # Ajouter au temps de service total
        if user_id not in self.service_data:
            self.service_data[user_id] = {
                "total_secondes": 0, 
                "membre_nom": str(membre),
                "dernier_service": datetime.now().isoformat()
            }
        
        self.service_data[user_id]["total_secondes"] += duree_reelle
        self.service_data[user_id]["dernier_service"] = datetime.now().isoformat()
        self.save_data(self.service_data, "service_data.json")
        
        embed = discord.Embed(title="🛑 SERVICE FORCÉ À LA FIN", color=0xff9900)
        embed.add_field(name="👤 Agent", value=membre.mention, inline=True)
        embed.add_field(name="🛡️ Par", value=ctx.author.mention, inline=True)
        embed.add_field(name="⏱️ Durée totale", value=f"{heures}h {minutes}min {secondes}s", inline=True)
        embed.add_field(name="🕐 Début", value=debut.strftime('%H:%M:%S'), inline=True)
        embed.add_field(name="🕐 Fin forcée", value=datetime.now().strftime('%H:%M:%S'), inline=True)
        
        await ctx.send(embed=embed)

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def clearservice(self, ctx, membre: discord.Member, heures: int, minutes: int = 0):
        """Supprimer du temps de service à un membre"""
        try:
            user_id = str(membre.id)
            
            if user_id not in self.service_data:
                await ctx.send(f"❌ {membre.mention} n'a pas de temps de service enregistré.")
                return
            
            # Convertir en secondes
            temps_a_supprimer = heures * 3600 + minutes * 60
            temps_actuel = self.service_data[user_id]["total_secondes"]
            
            if temps_a_supprimer >= temps_actuel:
                # Supprimer tout le temps
                ancien_heures = int(temps_actuel // 3600)
                ancien_minutes = int((temps_actuel % 3600) // 60)
                del self.service_data[user_id]
                await ctx.send(f"✅ Temps supprimé: {ancien_heures}h {ancien_minutes}min")
            else:
                # Supprimer une partie
                self.service_data[user_id]["total_secondes"] -= temps_a_supprimer
                nouvelles_heures = int(self.service_data[user_id]["total_secondes"] // 3600)
                nouvelles_minutes = int((self.service_data[user_id]["total_secondes"] % 3600) // 60)
                await ctx.send(f"✅ {heures}h {minutes}min supprimés. Nouveau total: {nouvelles_heures}h {nouvelles_minutes}min")
            
            self.save_data(self.service_data, "service_data.json")
            
        except Exception as e:
            await ctx.send(f"❌ Erreur: {e}")
            print(f"Erreur clearservice: {e}")

    @commands.command()
    async def time(self, ctx, membre: discord.Member = None):
        """Voir le temps de service d'un membre (Whitelist only)"""
        # VÉRIFICATION WHITELIST
        whitelist_cog = self.bot.get_cog('WhitelistSystem')
        if whitelist_cog and not await whitelist_cog.check_whitelist(ctx):
            await ctx.send("❌ Vous n'avez pas la permission d'utiliser cette commande.")
            return
        
        if not membre:
            await ctx.send("❌ Veuillez mentionner un membre: `!time @membre`")
            return
        
        user_id = str(membre.id)
        
        # Vérifier si en service
        en_service = user_id in self.patrouilles_data
        temps_total = self.service_data.get(user_id, {}).get("total_secondes", 0)
        
        # Convertir le temps total
        heures_total = int(temps_total // 3600)
        minutes_total = int((temps_total % 3600) // 60)
        
        embed = discord.Embed(title="⏰ TEMPS DE SERVICE", color=0x0099ff)
        embed.add_field(name="👤 Agent", value=membre.mention, inline=True)
        
        if en_service:
            patrouille = self.patrouilles_data[user_id]
            debut = datetime.fromisoformat(patrouille["debu"])
            duree_actuelle = (datetime.now() - debut).total_seconds()
            h_actuelles = int(duree_actuelle // 3600)
            m_actuelles = int((duree_actuelle % 3600) // 60)
            s_actuelles = int(duree_actuelle % 60)
            
            embed.add_field(name="🚦 Statut", value="🟢 EN SERVICE", inline=True)
            embed.add_field(name="⏱️ Durée actuelle", value=f"{h_actuelles}h {m_actuelles}min {s_actuelles}s", inline=True)
            embed.add_field(name="🕐 Début", value=debut.strftime('%H:%M:%S'), inline=True)
        else:
            embed.add_field(name="🚦 Statut", value="🔴 HORS SERVICE", inline=True)
        
        embed.add_field(name="⏰ Service total", value=f"{heures_total}h {minutes_total}min", inline=True)
        
        if user_id in self.service_data and "dernier_service" in self.service_data[user_id]:
            dernier = datetime.fromisoformat(self.service_data[user_id]["dernier_service"])
            embed.add_field(name="📅 Dernier service", value=dernier.strftime('%d/%m/%Y %H:%M'), inline=True)
        
        # Ajouter le rang dans le classement
        if self.service_data:
            sorted_times = sorted([data["total_secondes"] for data in self.service_data.values()], reverse=True)
            if temps_total in sorted_times:
                rang = sorted_times.index(temps_total) + 1
                embed.add_field(name="🏆 Rang", value=f"{rang}/{len(self.service_data)}", inline=True)
        
        await ctx.send(embed=embed)

    @commands.command()
    async def mytime(self, ctx):
        """Voir mon propre temps de service"""
        user_id = str(ctx.author.id)
        
        # Vérifier si en service
        en_service = user_id in self.patrouilles_data
        temps_total = self.service_data.get(user_id, {}).get("total_secondes", 0)
        
        # Convertir le temps total
        heures_total = int(temps_total // 3600)
        minutes_total = int((temps_total % 3600) // 60)
        
        embed = discord.Embed(title="⏰ MON TEMPS DE SERVICE", color=0x7289da)
        embed.add_field(name="👤 Agent", value=ctx.author.mention, inline=True)
        
        if en_service:
            patrouille = self.patrouilles_data[user_id]
            debut = datetime.fromisoformat(patrouille["debut"])
            duree_actuelle = (datetime.now() - debut).total_seconds()
            h_actuelles = int(duree_actuelle // 3600)
            m_actuelles = int((duree_actuelle % 3600) // 60)
            s_actuelles = int(duree_actuelle % 60)
            
            embed.add_field(name="🚦 Statut", value="🟢 EN SERVICE", inline=True)
            embed.add_field(name="⏱️ Durée actuelle", value=f"{h_actuelles}h {m_actuelles}min {s_actuelles}s", inline=True)
            embed.add_field(name="🕐 Début", value=debut.strftime('%H:%M:%S'), inline=True)
        else:
            embed.add_field(name="🚦 Statut", value="🔴 HORS SERVICE", inline=True)
        
        embed.add_field(name="⏰ Service total", value=f"{heures_total}h {minutes_total}min", inline=True)
        
        if user_id in self.service_data and "dernier_service" in self.service_data[user_id]:
            dernier = datetime.fromisoformat(self.service_data[user_id]["dernier_service"])
            embed.add_field(name="📅 Dernier service", value=dernier.strftime('%d/%m/%Y %H:%M'), inline=True)
        
        # Ajouter le rang dans le classement
        if self.service_data:
            sorted_times = sorted([data["total_secondes"] for data in self.service_data.values()], reverse=True)
            if temps_total in sorted_times:
                rang = sorted_times.index(temps_total) + 1
                embed.add_field(name="🏆 Rang", value=f"{rang}/{len(self.service_data)}", inline=True)
        
        await ctx.send(embed=embed)

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def resttime(self, ctx, membre: discord.Member):
        """Réinitialiser le temps de service d'un membre spécifique"""
        # VÉRIFICATION WHITELIST
        whitelist_cog = self.bot.get_cog('WhitelistSystem')
        if whitelist_cog and not await whitelist_cog.check_whitelist(ctx):
            await ctx.send("❌ Vous n'avez pas la permission d'utiliser cette commande.")
            return
        
        user_id = str(membre.id)
        
        if user_id not in self.service_data:
            await ctx.send(f"❌ {membre.mention} n'a pas de temps de service enregistré.")
            return
        
        # Sauvegarder l'ancien temps pour l'affichage
        ancien_temps = self.service_data[user_id]["total_secondes"]
        ancien_heures = int(ancien_temps // 3600)
        ancien_minutes = int((ancien_temps % 3600) // 60)
        
        # Réinitialiser le temps
        del self.service_data[user_id]
        self.save_data(self.service_data, "service_data.json")
        
        await ctx.send(f"✅ Temps de service réinitialisé pour {membre.mention} (ancien temps: {ancien_heures}h {ancien_minutes}min)")

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def resttimeall(self, ctx):
        """Réinitialiser le temps de service de tous les membres"""
        # VÉRIFICATION WHITELIST
        whitelist_cog = self.bot.get_cog('WhitelistSystem')
        if whitelist_cog and not await whitelist_cog.check_whitelist(ctx):
            await ctx.send("❌ Vous n'avez pas la permission d'utiliser cette commande.")
            return
        
        if not self.service_data:
            await ctx.send("❌ Aucun temps de service enregistré.")
            return
        
        # Compter le nombre de membres affectés
        nb_membres = len(self.service_data)
        
        # Réinitialiser tous les temps
        self.service_data = {}
        self.save_data(self.service_data, "service_data.json")
        
        await ctx.send(f"✅ Temps de service réinitialisé pour tous les membres ({nb_membres} membres affectés)")

async def setup(bot):
    await bot.add_cog(PatrouilleSystem(bot))