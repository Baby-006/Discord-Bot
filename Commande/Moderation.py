import discord
from discord.ext import commands
from datetime import datetime, timedelta
import json
import os
import re
import asyncio

# Fichiers pour stocker les données persistantes
BL_FILE = "bl_data.json"
REFUS_FILE = "refus_data.json"
RECRUTEMENT_DATA_FILE = "recrutement_data.json"

class ModerationCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.bl_data = self.load_data(BL_FILE)
        self.refus_data = self.load_data(REFUS_FILE)
        self.recrutement_data = self.load_data(RECRUTEMENT_DATA_FILE)
        # ID du rôle qui peut utiliser !accepter et !refuser sans whitelist
        self.recruteur_role_id = 1337103571187138571

    def load_data(self, filename):
        """Charger les données depuis un fichier JSON"""
        if os.path.exists(filename):
            try:
                with open(filename, 'r') as f:
                    return json.load(f)
            except:
                return {}
        return {}

    def save_data(self, data, filename):
        """Sauvegarder les données dans un fichier JSON"""
        with open(filename, 'w') as f:
            json.dump(data, f)

    async def has_recruteur_permission(self, ctx):
        """Vérifier si l'utilisateur a le rôle recruteur ou est whitelisté"""
        # Vérifier d'abord si l'utilisateur a le rôle recruteur
        recruteur_role = ctx.guild.get_role(self.recruteur_role_id)
        if recruteur_role and recruteur_role in ctx.author.roles:
            return True
        
        # Sinon, vérifier la whitelist via le système existant
        whitelist_cog = self.bot.get_cog('WhitelistSystem')
        if whitelist_cog:
            return await whitelist_cog.check_whitelist(ctx)
        
        return False

    async def has_bl_permission(self, ctx):
        """Vérifier si l'utilisateur peut utiliser !bl (admin ou whitelist)"""
        # Administrateurs
        if ctx.author.guild_permissions.administrator:
            return True
            
        # Whitelist
        whitelist_cog = self.bot.get_cog('WhitelistSystem')
        if whitelist_cog and await whitelist_cog.check_whitelist(ctx):
            return True
        
        return False

    async def has_info_permission(self, ctx):
        """Vérifier si l'utilisateur peut utiliser !info"""
        # Administrateurs
        if ctx.author.guild_permissions.administrator:
            return True
            
        # Rôle recruteur
        recruteur_role = ctx.guild.get_role(self.recruteur_role_id)
        if recruteur_role and recruteur_role in ctx.author.roles:
            return True
        
        # Whitelist
        whitelist_cog = self.bot.get_cog('WhitelistSystem')
        if whitelist_cog and await whitelist_cog.check_whitelist(ctx):
            return True
        
        return False

    async def cleanup_old_refus(self):
        """Nettoyer les refus expirés"""
        await self.bot.wait_until_ready()
        guild = self.bot.get_guild(1253685769021816872)
        
        if not guild:
            return

        role_refus = guild.get_role(1337103621317464127)
        if not role_refus:
            return

        current_time = datetime.now().timestamp()
        members_to_clean = []

        for member_id, expiry_time in list(self.refus_data.items()):
            if current_time > expiry_time:
                member = guild.get_member(int(member_id))
                if member and role_refus in member.roles:
                    members_to_clean.append(member)
                del self.refus_data[member_id]

        for member in members_to_clean:
            try:
                await member.remove_roles(role_refus)
                print(f"✅ Rôle refus retiré de {member} (expiré)")
            except:
                print(f"❌ Impossible de retirer le rôle de {member}")

        self.save_data(self.refus_data, REFUS_FILE)

    async def check_refus_expiry(self, member):
        """Vérifier et retirer le rôle après 1 semaine"""
        await asyncio.sleep(604800)  # 7 jours = 604800 secondes
        
        role_refus = member.guild.get_role(1337103621317464127)
        if role_refus and role_refus in member.roles:
            try:
                await member.remove_roles(role_refus)
                print(f"✅ Rôle refus retiré de {member} après 1 semaine")
                
                # Supprimer des données
                if str(member.id) in self.refus_data:
                    del self.refus_data[str(member.id)]
                    self.save_data(self.refus_data, REFUS_FILE)
                    
            except Exception as e:
                print(f"❌ Erreur retrait rôle: {e}")

    @commands.Cog.listener()
    async def on_ready(self):
        """Quand le bot est prêt, nettoyer les anciens refus"""
        await self.cleanup_old_refus()

    # Commandes BLACKLIST
    @commands.command()
    async def bl(self, ctx, membre_input: str = None, uid: str = None, *, raison: str = None):
        """Blacklist un membre avec UID (en retirant tous ses rôles sauf 1337103626006429777)"""
        
        # Vérifier les permissions (admin ou whitelist)
        if not await self.has_bl_permission(ctx):
            await ctx.send("❌ Vous n'avez pas la permission d'utiliser cette commande.")
            return
        
        # Vérifier si tous les arguments sont présents
        if membre_input is None or uid is None or raison is None:
            await ctx.send("❌ **Utilisation incorrecte !**\n"
                           "**Format:** `!bl @membre UID raison` OU `!bl ID_Discord UID raison`\n\n"
                           "**Exemples:**\n`!bl @JohnDoe 1234567890 Tricherie`\n`!bl 1374799431072878702 1234567890 Tricherie`\n\n"
                           "*Assurez-vous de spécifier le membre (mention ou ID), d'inclure l'UID et la raison.*")
            return

        membre = None
        membre_id = None
        membre_name = membre_input
        
        # Essayer de trouver le membre par mention ou ID
        try:
            # Si c'est une mention
            if membre_input.startswith('<@') and membre_input.endswith('>'):
                member_id_str = membre_input.replace('<@', '').replace('>', '').replace('!', '')
                membre = ctx.guild.get_member(int(member_id_str))
                if membre:
                    membre_id = str(membre.id)
                    membre_name = str(membre)
                else:
                    membre_id = member_id_str
                    membre_name = f"Utilisateur {member_id_str}"
            # Si c'est un ID numérique
            elif membre_input.isdigit():
                membre = ctx.guild.get_member(int(membre_input))
                if membre:
                    membre_id = str(membre.id)
                    membre_name = str(membre)
                else:
                    membre_id = membre_input
                    membre_name = f"Utilisateur {membre_input}"
            # Si c'est un nom (dernier recours)
            else:
                # Chercher par nom
                for member in ctx.guild.members:
                    if membre_input.lower() in member.name.lower() or membre_input.lower() in member.display_name.lower():
                        membre = member
                        membre_id = str(member.id)
                        membre_name = str(member)
                        break
                if membre is None:
                    membre_id = "Inconnu"
                    membre_name = membre_input
        except:
            membre_id = "Erreur"
            membre_name = membre_input

        if membre == ctx.guild.me or (membre and membre == ctx.guild.owner):
            await ctx.send("❌ Impossible de blacklist ce membre.")
            return

        # IDs salons
        salon_confirmation_id = 1337103908698325066

        # IDs rôles
        role_bl_id = 1337103619916431453
        role_a_garder_id = 1337103626006429777

        try:
            salon_confirmation = self.bot.get_channel(salon_confirmation_id)
            role_bl = ctx.guild.get_role(role_bl_id)
            role_a_garder = ctx.guild.get_role(role_a_garder_id)

            if not role_bl:
                await ctx.send("❌ Rôle blacklist introuvable.")
                return

            # ✅ Vérifier si le membre est sur le serveur avant de modifier les rôles
            if membre:
                # ✅ Retirer tous les rôles sauf celui à garder
                for role in membre.roles:
                    if role != ctx.guild.default_role and role != role_a_garder:
                        try:
                            await membre.remove_roles(role)
                        except:
                            print(f"❌ Impossible de retirer le rôle {role.name} de {membre}")

                # ✅ Ajouter le rôle blacklist
                try:
                    await membre.add_roles(role_bl)
                except:
                    print(f"❌ Impossible d'ajouter le rôle blacklist à {membre}")
            else:
                # Si le membre n'est pas sur le serveur, juste un message d'info
                await ctx.send("ℹ️ Membre non présent sur le serveur, blacklist enregistrée sans modification de rôles.")

            # ✅ Sauvegarde dans la base
            bl_time = datetime.now().timestamp()
            self.bl_data[membre_id if membre_id != "Inconnu" and membre_id != "Erreur" else membre_input] = {
                "uid": uid,
                "timestamp": bl_time,
                "raison": raison,
                "recruteur": ctx.author.id,
                "recruteur_name": str(ctx.author),
                "membre_name": membre_name,
                "discord_id": membre_id if membre_id != "Inconnu" and membre_id != "Erreur" else membre_input
            }
            self.save_data(self.bl_data, BL_FILE)

            # Supprimer les données de recrutement si existantes
            if membre and str(membre.id) in self.recrutement_data:
                del self.recrutement_data[str(membre.id)]
                self.save_data(self.recrutement_data, RECRUTEMENT_DATA_FILE)

            # === Embed confirmation staff (pour le salon 1337103908698325066) ===
            embed_detaille = discord.Embed(title="🏴 Membre blacklisté", color=0x000000)
            embed_detaille.add_field(name="Recruteur:", value=f"{ctx.author.mention}\n(ID: {ctx.author.id})", inline=False)
            
            if membre:
                embed_detaille.add_field(name="Membre:", value=f"{membre.mention}\n(ID: {membre.id})", inline=False)
            else:
                embed_detaille.add_field(name="Membre:", value=f"{membre_name}\n(ID: {membre_id})", inline=False)
                
            embed_detaille.add_field(name="UID:", value=uid, inline=True)
            embed_detaille.add_field(name="Raison:", value=raison, inline=False)
            embed_detaille.add_field(name="Statut:", value="**ACTIF** 🏴", inline=False)
            embed_detaille.add_field(name="Date:", value=f"<t:{int(bl_time)}:F>", inline=False)
            embed_detaille.set_footer(text=f"Blacklist le {datetime.now().strftime('%d/%m/%Y à %H:%M')}")
            
            if ctx.guild.icon:
                embed_detaille.set_thumbnail(url=ctx.guild.icon.url)

            if salon_confirmation:
                await salon_confirmation.send(embed=embed_detaille)

            if membre:
                await ctx.send(f"✅ {membre.mention} a bien été blacklist.")
            else:
                await ctx.send(f"✅ {membre_name} (ID: {membre_id}) a bien été blacklist.")

        except Exception as e:
            print(f"❌ Erreur BL: {e}")
            await ctx.send(f"❌ Erreur: {e}")

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def unbl(self, ctx, *, search: str):
        """Retirer une blacklist par UID, ID Discord ou NOM"""

        # Si c'est une mention
        if search.startswith('<@') and search.endswith('>'):
            search = search.replace('<@', '').replace('>', '').replace('!', '')

        found = False
        member_to_unbl = None

        for member_id, data in list(self.bl_data.items()):
            if search in [data['uid'], member_id, data['membre_name']]:
                found = True
                member_to_unbl = member_id
                break

        if not found:
            await ctx.send(f"❌ Aucun membre blacklisté trouvé pour `{search}`.")
            return

        try:
            member = ctx.guild.get_member(int(member_to_unbl))
            role_bl = ctx.guild.get_role(1337103619916431453)

            if member and role_bl and role_bl in member.roles:
                await member.remove_roles(role_bl)

            bl_data = self.bl_data[member_to_unbl]
            del self.bl_data[member_to_unbl]
            self.save_data(self.bl_data, BL_FILE)

            # AJOUTER l'ID Discord comme demandé
            embed = discord.Embed(
                title="✅ Blacklist retirée",
                color=0x00ff00,
                description=f"La blacklist de **{bl_data['membre_name']}** a été supprimée."
            )
            embed.add_field(name="ID Discord:", value=bl_data['discord_id'], inline=True)
            embed.add_field(name="UID:", value=bl_data['uid'], inline=True)
            embed.add_field(name="🛡️ Retiré par:", value=ctx.author.mention, inline=True)
            embed.add_field(name="📅 Date:", value=f"<t:{int(datetime.now().timestamp())}:F>", inline=False)
            await ctx.send(embed=embed)

        except Exception as e:
            print(f"❌ Erreur unbl: {e}")
            await ctx.send(f"❌ Erreur lors de la suppression: {e}")

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def unblall(self, ctx):
        """Retirer toutes les blacklists actives du serveur"""
        try:
            role_bl = ctx.guild.get_role(1337103619916431453)
            if not role_bl:
                await ctx.send("❌ Rôle blacklist introuvable.")
                return

            count = 0
            for member in role_bl.members:
                await member.remove_roles(role_bl, reason="Unblacklist global")
                count += 1

            self.bl_data.clear()
            self.save_data(self.bl_data, BL_FILE)

            embed = discord.Emembed(
                title="✅ Blacklists réinitialisées",
                color=0x00ff00,
                description=f"Toutes les blacklists ont été supprimées.\n\n🔓 **{count} membre(s)** libéré(s)."
            )
            await ctx.send(embed=embed)

        except Exception as e:
            print(f"❌ Erreur unblall: {e}")
            await ctx.send(f"❌ Erreur lors du unblall: {e}")

    @commands.command()
    async def checkbl(self, ctx, *, search: str):
        """Vérifier une blacklist par UID, ID Discord ou NOM"""
        # Vérifier les permissions (admin ou whitelist)
        if not await self.has_bl_permission(ctx):
            await ctx.send("❌ Vous n'avez pas la permission d'utiliser cette commande.")
            return
            
        found = False

        if search.startswith('<@') and search.endswith('>'):
            search = search.replace('<@', '').replace('>', '').replace('!', '')

        for member_id, data in self.bl_data.items():
            if search in [data['uid'], member_id, data['membre_name']]:
                # AJOUTER l'ID Discord comme demandé
                embed = discord.Embed(
                    title="🔍 Information Blacklist", 
                    color=0xff0000
                )
                embed.add_field(name="👤 Membre:", value=data['membre_name'], inline=True)
                embed.add_field(name="🔢 ID Discord:", value=data['discord_id'], inline=True)
                embed.add_field(name="🔢 UID:", value=data['uid'], inline=True)
                embed.add_field(name="📝 Raison:", value=data['raison'], inline=False)
                embed.add_field(name="🛡️ Recruteur:", value=data['recruteur_name'], inline=True)
                embed.add_field(name="📅 Date:", value=f"<t:{int(data['timestamp'])}:F>", inline=True)
                embed.add_field(name="🏴 Statut:", value="**ACTIF** 🏴", inline=True)
                await ctx.send(embed=embed)
                found = True
                break

        if not found:
            await ctx.send(f"✅ Aucun résultat, `{search}` n'est pas blacklisté.")

    @commands.command()
    async def listbl(self, ctx):
        """Lister toutes les blacklists actives"""
        # Vérifier les permissions (admin ou whitelist)
        if not await self.has_bl_permission(ctx):
            await ctx.send("❌ Vous n'avez pas la permission d'utiliser cette commande.")
            return
            
        if not self.bl_data:
            await ctx.send("✅ Aucune blacklist active actuellement.")
            return

        # AJOUTER l'ID Discord comme demandé
        embed = discord.Embed(
            title="📋 Liste des Blacklists Actives",
            color=0x000000,
            description=f"**{len(self.bl_data)}** blacklist(s) active(s)"
        )
        for member_id, data in self.bl_data.items():
            embed.add_field(
                name=f"🏴 {data['membre_name']} - ID: {data['discord_id']} - UID: {data['uid']}",
                value=f"**Raison:** {data['raison']}\n**Date:** <t:{int(data['timestamp'])}:R>\n**Par:** {data['recruteur_name']}",
                inline=False
            )
        await ctx.send(embed=embed)

    # Commandes RECRUTEMENT
    @commands.command()
    async def refuser(self, ctx, membre: discord.Member = None, uid: str = None, *, raison: str = None):
        """Commande pour refuser un membre (1 semaine)"""
        
        # Vérifier les permissions (rôle recruteur OU whitelist)
        if not await self.has_recruteur_permission(ctx):
            await ctx.send("❌ Vous n'avez pas la permission d'utiliser cette commande.")
            return
        
        # Vérification des paramètres obligatoires
        if membre is None or uid is None or raison is None:
            embed_error = discord.Embed(
                title="❌ Utilisation incorrecte !",
                description="**Format:** `!refuser @membre UID raison`\n\n"
                           "**Exemple:** `!refuser @JohnDoe 1234567890 Manque de motivation`\n\n"
                           "*Assurez-vous de mentionner le membre, d'inclure l'UID et la raison.*",
                color=0xff0000
            )
            await ctx.send(embed=embed_error)
            return
        
        # Vérifier si le membre est blacklisté
        if str(membre.id) in self.bl_data:
            await ctx.send("❌ Ce membre est blacklisté, impossible de le refuser.")
            return
            
        if membre == ctx.guild.me:
            await ctx.send("❌ Je ne peux pas me gérer moi-même.")
            return
            
        if membre == ctx.guild.owner:
            await ctx.send("❌ Je ne peux pas gérer le propriétaire du serveur.")
            return

        # Salons
        salon_refus_id = 1337103834190708869
        salon_confirmation_id = 1337103910040633406
        
        salon_refus = self.bot.get_channel(salon_refus_id)
        salon_confirmation = self.bot.get_channel(salon_confirmation_id)
        
        if not salon_refus or not salon_confirmation:
            await ctx.send("❌ Salon introuvable.")
            return

        # Rôles
        role_ajouter_id = 1337103621317464127
        roles_a_retirer_ids = [1337103566187266120, 1337103589251878953, 1337103590443061358, 1337103617563299890]
        
        try:
            role_a_ajouter = ctx.guild.get_role(role_ajouter_id)
            
            if not role_a_ajouter:
                await ctx.send("❌ Rôle à ajouter introuvable.")
                return
            
            # 1. Retirer les anciens rôles
            roles_a_retirer = []
            for role_id in roles_a_retirer_ids:
                role = ctx.guild.get_role(role_id)
                if role and role in membre.roles:
                    roles_a_retirer.append(role)
            
            if roles_a_retirer:
                await membre.remove_roles(*roles_a_retirer)
                print("✅ Rôles retirés")
            
            # 2. Ajouter le rôle temporaire (1 semaine)
            await membre.add_roles(role_a_ajouter)
            print("✅ Rôle refus ajouté pour 1 semaine")
            
            # 3. Sauvegarder dans les données persistantes
            expiry_time = (datetime.now() + timedelta(weeks=1)).timestamp()
            self.refus_data[str(membre.id)] = expiry_time
            self.save_data(self.refus_data, REFUS_FILE)
            
            # 4. Sauvegarder les informations de recrutement
            self.recrutement_data[str(membre.id)] = {
                "uid": uid,
                "raison": raison,
                "recruteur": ctx.author.id,
                "recruteur_name": str(ctx.author),
                "date": datetime.now().isoformat(),
                "type": "refus",
                "expiration": expiry_time
            }
            self.save_data(self.recrutement_data, RECRUTEMENT_DATA_FILE)
            
            # 5. Démarrer le timer de suppression
            asyncio.create_task(self.check_refus_expiry(membre))
            
            # 6. Envoyer les embeds (SANS RAISON dans le salon refus)
            embed_refus = discord.Embed(
                title="**Résultats Recrutements**",
                description=f"Recruteur : {ctx.author.mention}",
                color=0xff0000
            )
            embed_refus.add_field(
                name="Votre candidature a été refusée.",
                value="**Vous pourrez retenter votre chance dans 1 semaine.**",
                inline=False
            )
            embed_refus.add_field(name="** **", value=f"<@{membre.id}>", inline=False)
            embed_refus.set_footer(text=f"By Baby • {datetime.now().strftime('%d/%m/%Y à %H:%M')}")
            
            if ctx.guild.icon:
                embed_refus.set_thumbnail(url=ctx.guild.icon.url)
            
            await salon_refus.send(embed=embed_refus)
            
            # Embed détaillé (avec UID et ID Discord)
            embed_detaille = discord.Embed(
                title="❌ RECRUTEMENT REFUSÉ",
                color=0xff0000
            )
            embed_detaille.add_field(name="👤 **Membre:**", value=f"{membre.mention}\n`{membre.id}`", inline=False)
            embed_detaille.add_field(name="🆔 **UID:**", value=uid, inline=False)
            embed_detaille.add_field(name="👨‍💼 **Recruteur:**", value=f"{ctx.author.mention}\n`{ctx.author.id}`", inline=False)
            embed_detaille.add_field(name="📝 **Raison:**", value=raison, inline=False)
            embed_detaille.add_field(name="⏰ **Durée:**", value="1 semaine", inline=False)
            embed_detaille.add_field(name="📅 **Expiration:**", value=f"<t:{int(expiry_time)}:R>", inline=False)
            embed_detaille.set_footer(text=f"Refusé le {datetime.now().strftime('%d/%m/%Y à %H:%M')}")
            
            if ctx.guild.icon:
                embed_detaille.set_thumbnail(url=ctx.guild.icon.url)
            
            await salon_confirmation.send(embed=embed_detaille)
            
            # Embed de confirmation
            embed_confirmation = discord.Embed(
                title="✅ __Recrutement refusé avec succès__",
                color=0xff0000
            )
            embed_confirmation.add_field(name="👤 **Membre:**", value=membre.mention, inline=False)
            embed_confirmation.add_field(name="🆔 **UID:**", value=uid, inline=False)
            embed_confirmation.add_field(name="📝 **Raison:**", value=raison, inline=False)
            embed_confirmation.add_field(name="⏰ **Durée:**", value="1 semaine", inline=False)
            embed_confirmation.set_footer(text=f"By Baby • {datetime.now().strftime('%d/%m/%Y à %H:%M')}")
            
            if ctx.guild.icon:
                embed_confirmation.set_thumbnail(url=ctx.guild.icon.url)
            
            await ctx.send(embed=embed_confirmation)
            
        except Exception as e:
            print(f"❌ Erreur: {e}")
            await ctx.send(f"❌ Erreur: {e}")

    @commands.command()
    async def accepter(self, ctx, membre: discord.Member = None, uid: str = None):
        """Commande pour accepter définitivement un membre"""
        
        # Vérifier les permissions (rôle recruteur OU whitelist)
        if not await self.has_recruteur_permission(ctx):
            await ctx.send("❌ Vous n'avez pas la permission d'utiliser cette commande.")
            return
        
        # Vérification des paramètres obligatoires
        if membre is None or uid is None:
            embed_error = discord.Embed(
                title="❌ Utilisation incorrecte !",
                description="**Format:** `!accepter @membre UID`\n\n"
                           "**Exemple:** `!accepter @JohnDoe 1234567890`\n\n"
                           "*Assurez-vous de mentionner le membre et d'inclure l'UID.*",
                color=0xff0000
            )
            await ctx.send(embed=embed_error)
            return
        
        # Vérifier si le membre est blacklisté
        if str(membre.id) in self.bl_data:
            await ctx.send("❌ Ce membre est blacklisté, impossible de l'accepter.")
            return
            
        # Éviter de se gérer soi-même
        if membre == ctx.guild.me:
            await ctx.send("❌ Je ne peux pas me gérer moi-même.")
            return
            
        # Éviter de gérer le propriétaire du serveur
        if membre == ctx.guild.owner:
            await ctx.send("❌ Je ne peux pas gérer le propriétaire du serveur.")
            return

        # Salons
        salon_embed_id = 1337103834190708869
        salon_confirmation_id = 1337103907461271634
        
        salon_embed = self.bot.get_channel(salon_embed_id)
        salon_confirmation = self.bot.get_channel(salon_confirmation_id)
        
        if not salon_embed or not salon_confirmation:
            await ctx.send("❌ Salon introuvable.")
            return

        # Rôles à ajouter
        roles_ajouter_ids = [1337103590443061358, 1337103617563299890, 1337103589251878953, 1337103566187266120]
        role_retirer_id = 1337103615650828481
        
        try:
            # Récupérer les rôles
            roles_a_ajouter = []
            for role_id in roles_ajouter_ids:
                role = ctx.guild.get_role(role_id)
                if role:
                    if role.position < ctx.guild.me.top_role.position:
                        roles_a_ajouter.append(role)
                else:
                    print(f"❌ Rôle introuvable: {role_id}")
            
            if not roles_a_ajouter:
                await ctx.send("❌ Aucun rôle valide à ajouter.")
                return
        
            role_a_retirer = ctx.guild.get_role(role_retirer_id)
            if role_a_retirer and role_a_retirer.position < ctx.guild.me.top_role.position:
                await membre.remove_roles(role_a_retirer)
                print("✅ Rôle retiré")
                
            # Changer le nom du membre
            ancien_nom = membre.display_name
            nom_clean = re.sub(r'^\[.*?\]\s*', '', ancien_nom)
            nouveau_nom = f"[Cadet-?] Nom_Prénom"
            
            # 1. Changer le nom du membre
            try:
                await membre.edit(nick=nouveau_nom)
                print("✅ Pseudonyme changé")
            except:
                print("❌ Impossible de changer le pseudonyme")
                nouveau_nom = ancien_nom
            
            # 2. Ajouter les nouveaux rôles
            if roles_a_ajouter:
                await membre.add_roles(*roles_a_ajouter)
                print("✅ Rôles ajoutés")
            
            # 3. Sauvegarder les informations de recrutement
            self.recrutement_data[str(membre.id)] = {
                "uid": uid,
                "recruteur": ctx.author.id,
                "recruteur_name": str(ctx.author),
                "date": datetime.now().isoformat(),
                "type": "acceptation",
                "nouveau_nom": nouveau_nom
            }
            self.save_data(self.recrutement_data, RECRUTEMENT_DATA_FILE)
            
            # 4. Envoyer l'embed de bienvenue dans le salon dédié
            embed_bienvenue = discord.Embed(
                title="**Résultats Recrutements**",
                description=f"Recruteur : {ctx.author.mention}\nMembre accepté : {membre.mention}",
                color=0x00f466
            )
            embed_bienvenue.add_field(name="Votre candidature a été acceptée.", value="**Bienvenue au sein du BCSO** 🌟", inline=False)
            embed_bienvenue.add_field(name="** **", value=f"<@{membre.id}>", inline=False)
            embed_bienvenue.set_footer(text=f"By Baby • Aujourd'hui à {datetime.now().strftime('%H:%M')}")
            
            if ctx.guild.icon:
                embed_bienvenue.set_thumbnail(url=ctx.guild.icon.url)
            
            await salon_embed.send(embed=embed_bienvenue)
            print("✅ Embed de bienvenue envoyé")
            
            # 5. ENVOYER LA CONFIRMATION DÉTAILLÉE DANS LE NOUVEAU SALON
            embed_detaille = discord.Embed(
                title="✅ RECRUTEMENT ACCEPTÉ",
                color=0x00ff40
            )
            embed_detaille.add_field(
                name="👤 **Membre:**",
                value=f"{membre.mention}\n`{membre.id}`",
                inline=False
            )
            embed_detaille.add_field(
                name="🆔 **UID:**",
                value=uid,
                inline=False
            )
            embed_detaille.add_field(
                name="👨‍💼 **Recruteur:**",
                value=f"{ctx.author.mention}\n`{ctx.author.id}`",
                inline=False
            )
            embed_detaille.add_field(
                name="📅 **Date d'acceptation:**",
                value=f"<t:{int(datetime.now().timestamp())}:F>",
                inline=False
            )
            embed_detaille.set_footer(text=f"Accepté le {datetime.now().strftime('%d/%m/%Y à %H:%M')}")
            
            if ctx.guild.icon:
                embed_detaille.set_thumbnail(url=ctx.guild.icon.url)
            
            await salon_confirmation.send(embed=embed_detaille)
            print("✅ Embed détaillé envoyé")
            
            # 6. ENVOYER L'EMBED DE CONFIRMATION DANS LE SALON DE COMMANDE
            embed_confirmation = discord.Embed(
                title="✅ __Recrutement accepté avec succès__",
                color=0x00ff40
            )
            embed_confirmation.add_field(
                name="👤 **Membre:**",
                value=membre.mention,
                inline=False
            )
            embed_confirmation.add_field(
                name="🆔 **UID:**",
                value=uid,
                inline=False
            )
            embed_confirmation.add_field(
                name="🎉 **Félicitations !**",
                value="Le membre a été accepté avec succès.",
                inline=False
            )
            embed_confirmation.set_footer(text=f"By Baby • Aujourd'hui à {datetime.now().strftime('%H:%M')}")
            
            if ctx.guild.icon:
                embed_confirmation.set_thumbnail(url=ctx.guild.icon.url)
            
            await ctx.send(embed=embed_confirmation)
            print("✅ Embed de confirmation envoyé")
            
        except Exception as e:
            print(f"❌ Erreur: {e}")
            await ctx.send(f"❌ Erreur: {e}")

    @commands.command()
    async def info(self, ctx, *, search: str = None):
        """Afficher les informations de recrutement d'un membre par mention, ID Discord ou UID"""
        # Vérifier les permissions (admin, recruteur OU whitelist)
        if not await self.has_info_permission(ctx):
            await ctx.send("❌ Vous n'avez pas la permission d'utiliser cette commande.")
            return
            
        if search is None:
            await ctx.send("❌ Veuillez spécifier un membre (mention, ID Discord ou UID).")
            return
        
        # Essayer de trouver le membre par mention ou ID Discord
        member = None
        
        # Si c'est une mention
        if search.startswith('<@') and search.endswith('>'):
            member_id = search.replace('<@', '').replace('>', '').replace('!', '')
            try:
                member = ctx.guild.get_member(int(member_id))
            except:
                pass
        # Si c'est un ID numérique
        elif search.isdigit():
            try:
                member = ctx.guild.get_member(int(search))
            except:
                pass
        
        # Si on n'a pas trouvé de membre, chercher par UID dans les données
        if member is None:
            for member_id, data in self.recrutement_data.items():
                if 'uid' in data and data['uid'].lower() == search.lower():
                    try:
                        member = ctx.guild.get_member(int(member_id))
                        break
                    except:
                        continue
        
        if member is None:
            await ctx.send(f"❌ Aucun membre trouvé pour `{search}`.")
            return
        
        member_id = str(member.id)
        
        # Vérifier si le membre est blacklisté
        is_blacklisted = member_id in self.bl_data
        
        # Créer l'embed d'information
        embed = discord.Embed(
            title=f"📋 Informations - {member}",
            color=0x0099ff
        )
        
        embed.add_field(name="👤 Membre", value=member.mention, inline=True)
        embed.add_field(name="🔢 ID Discord", value=member.id, inline=True)
        
        # Ajouter le statut BL si blacklisté
        if is_blacklisted:
            bl_data = self.bl_data[member_id]
            embed.add_field(name="🏴 Statut", value="**BLACKLIST** 🏴", inline=True)
            embed.add_field(name="🆔 UID", value=bl_data.get('uid', 'Non spécifié'), inline=True)
            embed.add_field(name="📝 Raison BL", value=bl_data.get('raison', 'Aucune raison spécifiée'), inline=False)
            embed.add_field(name="🛡️ Recruteur BL", value=bl_data.get('recruteur_name', 'Inconnu'), inline=True)
            embed.add_field(name="📅 Date BL", value=f"<t:{int(bl_data['timestamp'])}:F>", inline=True)
        elif member_id in self.recrutement_data:
            # Afficher les informations de recrutement normales
            data = self.recrutement_data[member_id]
            embed.add_field(name="🆔 UID", value=data.get('uid', 'Non spécifié'), inline=True)
            embed.add_field(name="📅 Date", value=datetime.fromisoformat(data['date']).strftime('%d/%m/%Y à %H:%M'), inline=True)
            
            if data['type'] == 'refus':
                embed.add_field(name="❌ Statut", value="Refusé", inline=True)
                embed.add_field(name="📝 Raison", value=data.get('raison', 'Aucune raison spécifiée'), inline=False)
                if 'expiration' in data:
                    embed.add_field(name="⏰ Expiration", value=f"<t:{int(data['expiration'])}:R>", inline=True)
            else:
                embed.add_field(name="✅ Statut", value="Accepté", inline=True)
                embed.add_field(name="📛 Nouveau nom", value=data.get('nouveau_nom', 'Non changé'), inline=True)
            
            recruteur = self.bot.get_user(data['recruteur'])
            if recruteur:
                embed.add_field(name="👨‍💼 Recruteur", value=recruteur.mention, inline=True)
            else:
                embed.add_field(name="👨‍💼 Recruteur", value=data.get('recruteur_name', 'Inconnu'), inline=True)
        else:
            embed.add_field(name="📊 Statut", value="Aucune information de recrutement", inline=True)
        
        embed.set_footer(text=f"ID: {member.id}")
        
        if ctx.guild.icon:
            embed.set_thumbnail(url=ctx.guild.icon.url)
        
        await ctx.send(embed=embed)

    def cog_unload(self):
        """Sauvegarder à la fermeture"""
        self.save_data(self.bl_data, BL_FILE)
        self.save_data(self.refus_data, REFUS_FILE)
        self.save_data(self.recrutement_data, RECRUTEMENT_DATA_FILE)

async def setup(bot):
    await bot.add_cog(ModerationCog(bot))