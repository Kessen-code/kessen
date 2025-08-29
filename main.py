import discord
from discord.ext import commands
import gspread
from oauth2client.service_account import ServiceAccountCredentials

# -------------------
# CONFIG (CUSTOMIZABLE)
# -------------------
TOKEN = "DISCORD_BOT_TOKEN"
GUILD_ID = 123456789012345678   # din server
PASS_MARK = 80
ROLE_ID_PASS = 987654321098765432  # rollen de skal få ved pass
FORM_LINK = "https://docs.google.com/forms/d/xxxxxx"
THEORY_DOC_LINK = "https://docs.google.com/document/d/xxxxxx"

# -------------------
# GOOGLE SHEETS SETUP
# -------------------
scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
creds = ServiceAccountCredentials.from_json_keyfile_name("credentials.json", scope)
client = gspread.authorize(creds)
sheet = client.open("Training Results").sheet1  # navnet på sheetet ditt

# -------------------
# DISCORD BOT SETUP
# -------------------
intents = discord.Intents.all()
bot = commands.Bot(command_prefix="!", intents=intents)


# ---------- VIEW 1: START BUTTON (in channel) ----------
class StartTrainingView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Start M1", style=discord.ButtonStyle.primary, custom_id="start_m1")
    async def start_m1(self, interaction: discord.Interaction, button: discord.ui.Button):
        embed = discord.Embed(
            title="Module 1 - Airline Introduction",
            description=(
                "Greetings, and welcome to your first Theory Training Module!\n\n"
                "This system will provide a fast and seamless training experience.\n\n"
                f"Please read the [Theory Document here]({THEORY_DOC_LINK})."
            ),
            color=discord.Color.blue()
        )
        view = ProceedToFormView()
        await interaction.user.send(embed=embed, view=view)
        await interaction.response.send_message("I sent you the module in DMs!", ephemeral=True)


# ---------- VIEW 2: PROCEED TO FORM (in DM) ----------
class ProceedToFormView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Proceed to Form", style=discord.ButtonStyle.success, custom_id="proceed_form")
    async def proceed_form(self, interaction: discord.Interaction, button: discord.ui.Button):
        embed = discord.Embed(
            title="M1 - Exam",
            description=(
                "Please complete the exam below, and then click **Check Result** once finished.\n\n"
                f"[Begin Exam]({FORM_LINK})"
            ),
            color=discord.Color.green()
        )
        view = CheckResultView()
        await interaction.user.send(embed=embed, view=view)
        await interaction.response.send_message("Exam link sent in DMs!", ephemeral=True)


# ---------- VIEW 3: CHECK RESULT (in DM) ----------
class CheckResultView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Check Result", style=discord.ButtonStyle.secondary, custom_id="check_result")
    async def check_result(self, interaction: discord.Interaction, button: discord.ui.Button):
        discord_user = str(interaction.user.id)

        try:
            data = sheet.get_all_records()
            score = None
            for row in data:
                if str(row["DiscordID"]) == discord_user:
                    score = int(row["Score"])
                    break

            if score is None:
                await interaction.response.send_message("❌ Could not find your result. Please contact staff.", ephemeral=True)
                return

            if score >= PASS_MARK:
                role = interaction.guild.get_role(ROLE_ID_PASS)
                member = interaction.guild.get_member(interaction.user.id)
                await member.add_roles(role)

                embed = discord.Embed(
                    title="✅ Passed!",
                    description=f"Score: **{score}** (Pass mark: {PASS_MARK})\n\nRoles updated. You may proceed to the next module.",
                    color=discord.Color.green()
                )
            else:
                embed = discord.Embed(
                    title="❌ Failed",
                    description=f"You scored **{score}** (Need {PASS_MARK}).\n\nPlease contact helpdesk for assistance.",
                    color=discord.Color.red()
                )

            await interaction.response.send_message(embed=embed, ephemeral=True)

        except Exception as e:
            await interaction.response.send_message(f"⚠ Error checking results: {e}", ephemeral=True)


# ---------- ADMIN REMARK GUI ----------
class RemarkView(discord.ui.View):
    def __init__(self, question, user_answer, correct_answer):
        super().__init__(timeout=None)
        self.question = question
        self.user_answer = user_answer
        self.correct_answer = correct_answer

    @discord.ui.button(label="Accept", style=discord.ButtonStyle.success)
    async def accept(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message(f"✅ Accepted answer: {self.user_answer}", ephemeral=True)

    @discord.ui.button(label="Decline", style=discord.ButtonStyle.danger)
    async def decline(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message(f"❌ Declined answer: {self.user_answer}", ephemeral=True)

    @discord.ui.button(label="Customize Score", style=discord.ButtonStyle.secondary)
    async def custom_score(self, interaction: discord.Interaction, button: discord.ui.Button):
        modal = CustomScoreModal()
        await interaction.response.send_modal(modal)


class CustomScoreModal(discord.ui.Modal, title="Customize Score"):
    new_score = discord.ui.TextInput(label="Enter new score", placeholder="e.g. 85", required=True)

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.send_message(f"✅ Custom score set to {self.new_score.value}", ephemeral=True)


@bot.tree.command(name="remark", description="Manually review a student's answer")
async def remark(interaction: discord.Interaction, user: discord.User):
    # Placeholder eksempel
    question = "What is the capital of France?"
    user_answer = "Berlin"
    correct_answer = "Paris"

    embed = discord.Embed(
        title=f"Remark {user.name}",
        description=f"**Question:** {question}\n"
                    f"*Their answer:* {user_answer}\n"
                    f"**Correct answer:** {correct_answer}",
        color=discord.Color.orange()
    )
    view = RemarkView(question, user_answer, correct_answer)
    await interaction.response.send_message(embed=embed, view=view, ephemeral=True)


# ---------- COMMAND TO SEND INITIAL MESSAGE ----------
@bot.command()
async def post_training(ctx):
    embed = discord.Embed(
        title="M1 - Theory Training",
        description="Press the button below to begin your M1 training module.",
        color=discord.Color.blue()
    )
    view = StartTrainingView()
    await ctx.send(embed=embed, view=view)


# ---------- RUN ----------
@bot.event
async def on_ready():
    print(f"✅ Logged in as {bot.user}")
    try:
        synced = await bot.tree.sync()
        print(f"Slash commands synced: {len(synced)}")
    except Exception as e:
        print(f"Failed to sync: {e}")

bot.run(TOKEN)
