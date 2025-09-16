import discord
from discord.ext import commands
from datetime import datetime
import json
import os

class GradeSystem(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.grades_data = self.load_data("grades_data.json")
        self.grades_hierarchy = {
            "Cadet": 1,
            "Député": 2,
            "Sergent": 3,
            "Lieutenant": 4,
            "Capitaine": 5,
            "Commandant": 6,
            "Sherif": 7
        }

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
    @commands.has_permissions(administrator=True)
    async def promouvoir(self, ctx, membre: discord.Member, grade: str):
        """Promouvoir un membre à un grade supérieur"""
        grade = grade.capitalize()
        
        if grade not in self.grades_hierarchy:
            grades_list = ", ".join(self.grades_hierarchy.keys())
            await ctx.send(f"❌ Grade invalide. Grades disponibles: {grades_list}")
            return
        
        user_id = str(membre.id)
        current_grade = self.grades_data.get(user_id, {}).get("grade", "Cadet")
        
        # Vérifier si la promotion est valide
        if self.grades_hierarchy[grade] <= self.grades_hierarchy.get(current_grade, 0):
            await ctx.send(f"❌ Impossible de promouvoir à un grade inférieur ou égal.")
            return
        
        # Mettre à jour le grade
        if user_id not in self.grades_data:
            self.grades_data[user_id] = {}
        
        self.grades_data[user_id].update({
            "grade": grade,
            "promu_le": datetime.now().isoformat(),
            "promu_par": ctx.author.name,
            "promu_par_id": ctx.author.id
        })
        
        self.save_data(self.grades_data, "grades_data.json")
        
        # Mettre à jour les rôles Discord
        grades_roles = {
            "Cadet": 1337103566187266120,
            "Député": 1337103589251878953,
            "Sergent": 1337103590443061358,
            "Lieutenant": 1337103617563299890,
            "Capitaine": 1337103619916431453,
            "Commandant": 1337103621317464127,
            "Sherif": 1337103626006429777
        }
        
        # Retirer les anciens rôles de grade
        for role_id in grades_roles.values():
            role = ctx.guild.get_role(role_id)
            if role and role in membre.roles:
                await membre.remove_roles(role)
        
        # Ajouter le nouveau rôle
        new_role = ctx.guild.get_role(grades_roles.get(grade))
        if new_role:
            await membre.add_roles(new_role)
        
        embed = discord.Embed(title="🎖️ PROMOTION", color=0x00ff00)
        embed.add_field(name="👤 Membre", value=membre.mention, inline=True)
        embed.add_field(name="📈 Ancien grade", value=current_grade, inline=True)
        embed.add_field(name="🎯 Nouveau grade", value=grade, inline=True)
        embed.add_field(name="🛡️ Par", value=ctx.author.mention, inline=True)
        embed.set_footer(text=f"Promu le {datetime.now().strftime('%d/%m/%Y à %H:%M')}")
        
        await ctx.send(embed=embed)

    @commands.command()
    async def grade(self, ctx, membre: discord.Member = None):
        """Voir le grade d'un membre"""
        membre = membre or ctx.author
        user_id = str(membre.id)
        
        grade_info = self.grades_data.get(user_id, {})
        grade = grade_info.get("grade", "Cadet")
        
        embed = discord.Embed(title=f"🎖️ Grade - {membre}", color=0x0099ff)
        embed.add_field(name="👤 Membre", value=membre.mention, inline=True)
        embed.add_field(name="🎯 Grade", value=grade, inline=True)
        
        if "promu_le" in grade_info:
            date_obj = datetime.fromisoformat(grade_info["promu_le"])
            embed.add_field(name="📅 Promu le", value=date_obj.strftime('%d/%m/%Y'), inline=True)
            embed.add_field(name="🛡️ Par", value=grade_info.get("promu_par", "Inconnu"), inline=True)
        
        await ctx.send(embed=embed)

async def setup(bot):
    await bot.add_cog(GradeSystem(bot))