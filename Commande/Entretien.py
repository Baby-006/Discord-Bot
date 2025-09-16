import discord
from discord.ext import commands

class Entretien(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # ID du rôle qui peut utiliser !entretien sans whitelist
        self.recruteur_role_id = 1337103571187138571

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

    @commands.command()
    async def entretien(self, ctx, membre: discord.Member):
        """Commande pour accepter l'entretien écrit et attribuer le rôle"""
        
        # Vérifier les permissions (rôle recruteur OU whitelist)
        if not await self.has_recruteur_permission(ctx):
            await ctx.send("❌ Vous n'avez pas la permission d'utiliser cette commande.")
            return
        
        # Message à envoyer
        message = (
            "🎊 Félicitations votre entretien écrit à été acceptée, désormais vous aurez que l'entretien orale à passer. "
            "Donc pour ceci je vous invite à étudier vos <#1337103813282234429>, <#1337103810480443482> et les <#1337103815492501594>. "
            "Vous avez une semaine pour la passer. Si vous êtes prêt en avance je vous invite à nous le prescrire dans <#1337103837097496667>."
        )
        
        # Envoyer le message dans le salon où la commande est exécutée
        await ctx.send(message)
        
        # Ajouter le rôle spécifique
        role_id = 1337103615650828481
        role = ctx.guild.get_role(role_id)
        
        if role:
            try:
                await membre.add_roles(role)
                # ⬇️ SUPPRIMER LA LIGNE DE SUPPRESSION AUTOMATIQUE
                await ctx.send(f"✅ Rôle {role.name} ajouté à {membre.mention}")
            except discord.Forbidden:
                await ctx.send("❌ Je n'ai pas la permission d'ajouter ce rôle.")
            except discord.HTTPException:
                await ctx.send("❌ Erreur lors de l'ajout du rôle.")
        else:
            await ctx.send("❌ Rôle introuvable.")

async def setup(bot):
    await bot.add_cog(Entretien(bot))