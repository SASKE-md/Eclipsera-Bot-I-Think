import discord
from discord.ext import commands
from discord.ui import Button, View, Modal, TextInput, Select
from discord import app_commands
from datetime import datetime, timedelta, timezone
import asyncio
import random
import os
from keep_alive import keep_alive

intents = discord.Intents.all()
bot = commands.Bot(command_prefix=("!", "#"), intents=intents)

# --- Creare Canale Logs (Numele)
LOG_CHANNELS = {
    "chat": "chat-logs",
    "media": "media-logs",
    "voice": "vc-logs",
    "names": "nickname-logs",
    "mod": "moderator-logs",
    "channels": "channel-logs"
}

# --- Channel IDs
WELCOME_CHANNEL_ID = 1196504427960479894
LEAVE_CHANNEL_ID = 1196504502019313694
LOG_CHANNEL_ID = 1397533890486337546 
BOOST_CHANNEL_ID = 1444343785923412079
# --- Nitro Gem
BOOST_ICON = "https://i.imgur.com/Ep71qBr.png"

# --- Role IDs ---
# Superior
ROLE_OWNER = 1127223706599563279
ROLE_STAFF = 1127223706599563276
# Culori
ROLE_RED = 1398048630081978391
ROLE_ORANGE = 1398048682460315802
ROLE_YELLOW = 1398048724739031140
ROLE_GREEN = 1398048850526077088
ROLE_BLUE = 1398048886911668294
ROLE_PURPLE = 1398048922831949904
ROLE_PINK = 1398048985809424444
ROLE_WHITE = 1398049026221277254
ROLE_GRAY = 1468290125749424280
ROLE_BLACK = 1398049065094348820
# Pronume
ROLE_HE_HIM = 1398064885409120397
ROLE_SHE_HER = 1398064951305830595
ROLE_SHE_THEY = 1455863796286623755
ROLE_HE_THEY = 1455864026004324433
ROLE_THEY_THEM = 1455864144896065599
# Games
ROLE_VIDEO_GAMES = 1454426875966521415
# Movies
ROLE_MOVIES_ID = 1468291553280917504
# Booster
ROLE_BOOSTER_ID = 1456573240339071029

# --- Verificare Daca Rolul Tau E Mai Mare
def is_above_bot():
    async def predicate(ctx_or_interaction):
        is_slash = isinstance(ctx_or_interaction, discord.Interaction)
        
        guild = ctx_or_interaction.guild
        author = ctx_or_interaction.user if is_slash else ctx_or_interaction.author

        if guild is None:
            return False

        bot_member = guild.me
        
        if author.top_role > bot_member.top_role:
            return True

        error_msg = "❌ You do not have access to this command, you do not have a Staff role."
        
        if is_slash:
            await ctx_or_interaction.response.send_message(error_msg, ephemeral=True)
        else:
            await ctx_or_interaction.send(error_msg)
            
        return False
    return commands.check(predicate)

## --- 1. Tickets System
class PermanentDeleteView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Delete Permanently", emoji="🗑️", style=discord.ButtonStyle.danger, custom_id="perm_delete_btn")
    async def delete_perm(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.guild_permissions.administrator:
            await interaction.response.send_message("🗑️ The channel is being permanently deleted...", ephemeral=False)
            await asyncio.sleep(3)
            await interaction.channel.delete()
        else:
            await interaction.response.send_message("❌ Only the Owner can delete logs!", ephemeral=True)

class CloseTicketView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Close Ticket", emoji="🔒", style=discord.ButtonStyle.danger, custom_id="close_ticket_btn")
    async def close_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        guild = interaction.guild
        channel = interaction.channel
        await interaction.response.send_message("🔒 **Ticket is closing...** \n\nIf you need more help you can create a new tick", ephemeral=False)
        await asyncio.sleep(2)
        
        owner_role = discord.utils.get(guild.roles, name="Owner")

        new_overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False), 
            guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True)
        }
        
        if owner_role: 
            new_overwrites[owner_role] = discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True)
            
        log_category = discord.utils.get(guild.categories, name="Tickets Logs") or await guild.create_category("Tickets Logs")
        await channel.edit(category=log_category, name=f"log-{channel.name}", overwrites=new_overwrites)
        
        embed_log = discord.Embed(title="📂 TICKET ARCHIVE", description="This ticket has been closed.\n\n**Access:** Owner only", color=0x4B3F64, timestamp=datetime.datetime.now())
        await channel.send(embed=embed_log, view=PermanentDeleteView())

class TicketModal(discord.ui.Modal):
    def __init__(self, category_name):
        super().__init__(title=f"Ticket: {category_name}")
        self.category_name = category_name
        self.problem = discord.ui.TextInput(
            label="Describe your problem", 
            style=discord.TextStyle.paragraph, 
            placeholder="Enter details here...", 
            required=True, 
            min_length=10
        )
        self.add_item(self.problem)

    async def on_submit(self, interaction: discord.Interaction):
        guild = interaction.guild
        user = interaction.user
        category = discord.utils.get(guild.categories, name="TICKETS") or await guild.create_category("TICKETS")
        
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False), 
            user: discord.PermissionOverwrite(view_channel=True, send_messages=True), 
            guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True),
            guild.get_role(ROLE_STAFF): discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True)
        }
        
        ticket_channel = await guild.create_text_channel(name=f"{user.name}-ticket", category=category, overwrites=overwrites)
        await interaction.response.send_message(f"✅ Ticket created: {ticket_channel.mention}", ephemeral=True)
        
        if self.category_name.lower() == "questions":
            descriere_ticket = (
                f"Hello {user.mention}, a staff member will be here to help you as soon as possible.\n\n"
                f"**Your question:**\n> {self.problem.value}\n\n"
                "If you have any more questions besides the one you asked, write them below."
            )
        else:
            descriere_ticket = (
                f"Hello {user.mention}, a staff member will be here to help you as soon as possible.\n\n"
                f"**Your message:**\n> {self.problem.value}\n\n"
                "If you have more details or evidence (images/video), please submit them below."
            )

        embed = discord.Embed(
            title="SISTEM SUPORT", 
            description=descriere_ticket, 
            color=0x4B3F64, 
            timestamp=datetime.datetime.now()
        )
        
        await ticket_channel.send(content=f"{user.mention} | <@&{ROLE_STAFF}>", embed=embed, view=CloseTicketView())

class TicketInitialView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Create ticket", emoji="📩", style=discord.ButtonStyle.secondary, custom_id="persistent_ticket_button")
    async def create_ticket_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        view = discord.ui.View()
        
        select = discord.ui.Select(
            placeholder="Choose category...", 
            options=[
                discord.SelectOption(label="Report a Member", description="Report a member who violated the rules.", emoji="👤"), 
                discord.SelectOption(label="Report a Staff Member", description="Report a staff member (abuse, behavior, etc.).", emoji="🛡️"), 
                discord.SelectOption(label="Questions", description="Do you have a question? Ask us here.", emoji="❓")
            ]
        )
        
        async def callback(inter: discord.Interaction):
            await inter.response.send_modal(TicketModal(select.values[0]))
            
        select.callback = callback
        view.add_item(select)
        await interaction.response.send_message("Choose the appropriate category for your problem:", view=view, ephemeral=True)

# --- 2. Giveaway System
class LeaveView(discord.ui.View):
    def __init__(self, original_view):
        super().__init__(timeout=60)
        self.original_view = original_view

    @discord.ui.button(label="Leave Giveaway", style=discord.ButtonStyle.danger)
    async def leave_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id in self.original_view.participants:
            self.original_view.participants.remove(interaction.user.id)
            msg = await interaction.channel.fetch_message(self.original_view.msg_id)
            await msg.edit(embed=self.original_view.create_embed())
            await interaction.response.edit_message(content="You have successfully left the giveaway!.", view=None)
        else:
            await interaction.response.edit_message(content="You are not entered the giveaway.", view=None)

class GiveawayView(discord.ui.View):
    def __init__(self, prize, end_timestamp, host_mention, winners_count, description):
        super().__init__(timeout=None)
        self.prize, self.end_timestamp, self.host_mention, self.winners_count, self.description = prize, end_timestamp, host_mention, winners_count, description
        self.participants = []
        self.msg_id = None

    def create_embed(self):
        return discord.Embed(title=self.prize, description=f"Ends: <t:{self.end_timestamp}:R>\nHosted by: {self.host_mention}\nEntries: **{len(self.participants)}**\nWinners: **{self.winners_count}**", color=0x4B3F64)

    @discord.ui.button(emoji="🎉", style=discord.ButtonStyle.blurple, custom_id="join_giveaway")
    async def join(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id not in self.participants:
            self.participants.append(interaction.user.id)
            await interaction.response.send_message("You signed up!", ephemeral=True)
            await interaction.message.edit(embed=self.create_embed())
        else:
            view = LeaveView(self)
            await interaction.response.send_message("You have already entered this giveaway! Wanna leave?", view=view, ephemeral=True)

class GiveawayModal(discord.ui.Modal, title='Create a Giveaway'):
    duration = discord.ui.TextInput(label='Duration (e.g. 1m, 1h, 1d)', placeholder='1 minute', required=True)
    winners = discord.ui.TextInput(label='Number of Winners', default='1', required=True)
    prize = discord.ui.TextInput(label='Prize', placeholder='Nitro, Robux, etc.', required=True)
    description = discord.ui.TextInput(label='Description', style=discord.TextStyle.paragraph, required=False)

    async def on_submit(self, interaction: discord.Interaction):
        raw_dur = self.duration.value.lower()
        seconds = 0
        try:
            if 'm' in raw_dur: seconds = int(raw_dur.replace('m', '')) * 60
            elif 'h' in raw_dur: seconds = int(raw_dur.replace('h', '')) * 3600
            elif 'd' in raw_dur: seconds = int(raw_dur.replace('d', '')) * 86400
            else: seconds = int(raw_dur) * 60
        except:
            return await interaction.response.send_message("Invalid duration! Use m, h or d.", ephemeral=True)
        await start_giveaway(interaction, seconds, int(self.winners.value), self.prize.value, self.description.value)

async def start_giveaway(interaction, seconds, winners_count, prize, description=None):
    end_time = datetime.datetime.now() + datetime.timedelta(seconds=seconds)
    timestamp = int(end_time.timestamp())
    view = GiveawayView(prize, timestamp, interaction.user.mention, winners_count, description)
    
    await interaction.response.send_message(f"The giveaway was successfully created!", ephemeral=True)
    msg = await interaction.channel.send(embed=view.create_embed(), view=view)
    view.msg_id = msg.id

    await asyncio.sleep(seconds)
    
    try:
        msg = await interaction.channel.fetch_message(msg.id)
    except: 
        return

    for item in view.children:
        item.disabled = True

    if not view.participants:
        fail_embed = discord.Embed(
            title=prize, 
            description="🛑 Giveaway ended, no participants!", 
            color=0x4B3F64
        )
        await msg.edit(embed=fail_embed, view=view)
        return

    actual_winners_list = random.sample(view.participants, k=min(len(view.participants), winners_count))
    mentions = ", ".join([f"<@{w}>" for w in actual_winners_list])
    label_winner = "Winner:" if len(actual_winners_list) == 1 else "Winners:"

    end_main_embed = discord.Embed(
        title=prize,
        description=f"Ended: <t:{timestamp}:R> (<t:{timestamp}:f>)\nHosted by: {interaction.user.mention}\nEntries: **{len(view.participants)}**\nWinners: **{len(actual_winners_list)}**",
        color=0x4B3F64
    )
    
    await msg.edit(embed=end_main_embed, view=view)

    win_embed = discord.Embed(
        description=f"### 🎉 Congratulations!\n\nYou won **{prize}**!\n\n**{label_winner}**\n{mentions}",
        color=0x4B3F64
    )
    win_embed.set_thumbnail(url="https://i.imgur.com/5jAaAig.gif") 
    await interaction.channel.send(content=mentions, embed=win_embed)

# --- 3. Roles System
class MultiRoleView(View):
    def __init__(self, role_type):
        super().__init__(timeout=None)
        self.role_type = role_type

    async def toggle_role(self, interaction: discord.Interaction, role_name: str, single_choice=False):
        guild = interaction.guild
        role = discord.utils.get(guild.roles, name=role_name)
        if not role: return await interaction.response.send_message(f"{role_name} role does not exist.!", ephemeral=True)
        
        if role in interaction.user.roles:
            await interaction.user.remove_roles(role)
            await interaction.response.send_message(f"{role_name} role removed.", ephemeral=True)
        else:
            if single_choice:
                color_names = ["red ✧.*", "orange ✧.*", "yellow ✧.*", "green ✧.*", "blue ✧.*", "purple ✧.*", "pink ✧.*", "white ✧.*", "gray ✧.*", "black ✧.*"]
                pronoun_names = ["He/Him ✧.*", "She/Her ✧.*", "She/They ✧.*", "He/They ✧.*", "They/Them ✧.*"]
                check_list = color_names if self.role_type == "colors" else pronoun_names
                to_rem = [discord.utils.get(guild.roles, name=n) for n in check_list if discord.utils.get(guild.roles, name=n) in interaction.user.roles]
                if to_rem: await interaction.user.remove_roles(*[r for r in to_rem if r])
            await interaction.user.add_roles(role)
            await interaction.response.send_message(f"You received {role_name}!", ephemeral=True)

class ColorView(MultiRoleView):
    def __init__(self): super().__init__("colors")
    @discord.ui.button(emoji="❤️", custom_id="c_red", row=0)
    async def red(self, interaction, button): await self.toggle_role(interaction, "Red ✧.*", True)
    @discord.ui.button(emoji="🧡", custom_id="c_orange", row=0)
    async def orange(self, interaction, button): await self.toggle_role(interaction, "Orange ✧.*", True)
    @discord.ui.button(emoji="💛", custom_id="c_yellow", row=0)
    async def yellow(self, interaction, button): await self.toggle_role(interaction, "Yellow ✧.*", True)
    @discord.ui.button(emoji="💚", custom_id="c_green", row=0)
    async def green(self, interaction, button): await self.toggle_role(interaction, "Green ✧.*", True)
    @discord.ui.button(emoji="💙", custom_id="c_blue", row=0)
    async def blue(self, interaction, button): await self.toggle_role(interaction, "Blue ✧.*", True)
    @discord.ui.button(emoji="💜", custom_id="c_purple", row=1)
    async def purple(self, interaction, button): await self.toggle_role(interaction, "Purple ✧.*", True)
    @discord.ui.button(emoji="🩷", custom_id="c_pink", row=1)
    async def pink(self, interaction, button): await self.toggle_role(interaction, "Pink ✧.*", True)
    @discord.ui.button(emoji="🤍", custom_id="c_white", row=1)
    async def white(self, interaction, button): await self.toggle_role(interaction, "White ✧.*", True)
    @discord.ui.button(emoji="🩶", custom_id="c_gray", row=1)
    async def gray(self, interaction, button): await self.toggle_role(interaction, "Gray ✧.*", True)
    @discord.ui.button(emoji="🖤", custom_id="c_black", row=1)
    async def black(self, interaction, button): await self.toggle_role(interaction, "Black ✧.*", True)

class PronounsView(MultiRoleView):
    def __init__(self): super().__init__("pronouns")
    @discord.ui.button(emoji="💙", custom_id="p_he")
    async def he(self, interaction, button): await self.toggle_role(interaction, "He/Him ✧.*", True)
    @discord.ui.button(emoji="🩷", custom_id="p_she")
    async def she(self, interaction, button): await self.toggle_role(interaction, "She/Her ✧.*", True)
    @discord.ui.button(emoji="💜", custom_id="p_st")
    async def st(self, interaction, button): await self.toggle_role(interaction, "She/They ✧.*", True)
    @discord.ui.button(emoji="🩶", custom_id="p_ht")
    async def ht(self, interaction, button): await self.toggle_role(interaction, "He/They ✧.*", True)
    @discord.ui.button(emoji="🤍", custom_id="p_tt")
    async def tt(self, interaction, button): await self.toggle_role(interaction, "They/Them ✧.*", True)

class GamesView(MultiRoleView):
    def __init__(self): super().__init__("games")
    @discord.ui.button(emoji="🎮", label="·˚ * Video Games ₊˚", style=discord.ButtonStyle.gray, custom_id="g_video")
    async def games(self, interaction, button): await self.toggle_role(interaction, "Video Games ✧.*")

class MoviesView(MultiRoleView):
    def __init__(self): super().__init__("movies")
    @discord.ui.button(emoji="🎬", label="·˚ * Fil Lover ₊˚", style=discord.ButtonStyle.gray, custom_id="movies")
    async def movies(self, interaction, button): await self.toggle_role(interaction, "Movies")

class VerifyView(View):
    def __init__(self): super().__init__(timeout=None)
    @discord.ui.button(label="Verify", style=discord.ButtonStyle.blurple, custom_id="verify_button")
    async def verify(self, interaction: discord.Interaction, button: discord.ui.Button):
        v_role = discord.utils.get(interaction.guild.roles, name="Verified")
        u_role = discord.utils.get(interaction.guild.roles, name="Unverified")
        if v_role in interaction.user.roles: await interaction.response.send_message("You are already verified!", ephemeral=True)
        else:
            if v_role: await interaction.user.add_roles(v_role)
            if u_role: await interaction.user.remove_roles(u_role)
            await interaction.response.send_message("Verified!", ephemeral=True)

# --- 4. Logs System
@bot.event
async def on_guild_channel_create(channel):
    log_channel = await get_log_channel(channel.guild, LOG_CHANNELS["channels"])
    if not log_channel: return

    moderator = "Unknown"
    async for entry in channel.guild.audit_logs(limit=1, action=discord.AuditLogAction.channel_create):
        if entry.target.id == channel.id:
            moderator = entry.user.mention
            break

    embed = discord.Embed(title="🆕 Channel Created", color=discord.Color.green())
    embed.add_field(name="Name", value=f"#{channel.name}")
    embed.add_field(name="Type", value=str(channel.type))
    embed.add_field(name="Created by", value=moderator)
    await log_channel.send(embed=embed)

@bot.event
async def on_guild_channel_delete(channel):
    log_channel = await get_log_channel(channel.guild, LOG_CHANNELS["channels"])
    if not log_channel: return

    moderator = "Unknown"
    async for entry in channel.guild.audit_logs(limit=1, action=discord.AuditLogAction.channel_delete):
        moderator = entry.user.mention
        break

    embed = discord.Embed(title="🗑️ Channel Deleted", color=discord.Color.red())
    embed.add_field(name="Name", value=f"#{channel.name}")
    embed.add_field(name="Deleted by", value=moderator)
    await log_channel.send(embed=embed)

@bot.event
async def on_guild_channel_update(before, after):
    log_channel = await get_log_channel(after.guild, LOG_CHANNELS["channels"])
    if not log_channel: return

    if before.name != after.name:
        moderator = "Unknown"
        async for entry in after.guild.audit_logs(limit=1, action=discord.AuditLogAction.channel_update):
            moderator = entry.user.mention
            break

        embed = discord.Embed(title="📝 Renamed Channel", color=discord.Color.orange())
        embed.add_field(name="Old", value=f"#{before.name}")
        embed.add_field(name="New", value=f"#{after.name}")
        embed.add_field(name="Modified by", value=moderator)
        await log_channel.send(embed=embed)

@bot.event
async def on_message_delete(message):
    if message.author.bot: return
    
    channel_key = "media" if message.attachments else "chat"
    log_channel = await get_log_channel(message.guild, LOG_CHANNELS[channel_key])

    if not log_channel: return

    embed = discord.Embed(
        title="🗑️ Message Deleted", 
        description=f"Message from {message.author.mention} deleted in {message.channel.mention}",
        color=discord.Color.red(), 
        timestamp=discord.utils.utcnow()
    )
    
    embed.add_field(name="Author", value=f"{message.author} ({message.author.id})", inline=False)
    embed.add_field(name="Conținut", value=message.content or "*No text*", inline=False)

    if message.attachments:
        attachment = message.attachments[0]
        image_extensions = ['.png', '.jpg', '.jpeg', '.gif', '.webp']
        is_image = any(attachment.filename.lower().endswith(ext) for ext in image_extensions)

        try:
            file = await attachment.to_file()
            
            if is_image:
                embed.set_image(url=f"attachment://{attachment.filename}")
                await log_channel.send(file=file, embed=embed)
            else:
                await log_channel.send(embed=embed)
                file = await attachment.to_file() 
                await log_channel.send(content=f"📁 Media file ({attachment.filename}):", file=file)
                
        except Exception as e:
            print(f"Error retrieving file: {e}")
            await log_channel.send(embed=embed)
    else:
        await log_channel.send(embed=embed)

@bot.event
async def on_message_edit(before, after):
    if before.author.bot: return
    if before.content == after.content: return

    log_channel = await get_log_channel(after.guild, LOG_CHANNELS["chat"])
    if not log_channel: return

    embed = discord.Embed(title="✏️ Message Edited", color=discord.Color.blue(), timestamp=discord.utils.utcnow())
    embed.add_field(name="Author", value=after.author.mention, inline=True)
    embed.add_field(name="Channel", value=after.channel.mention, inline=True)
    embed.add_field(name="Before", value=before.content or "*No text*", inline=False)
    embed.add_field(name="After", value=after.content or "*No text*", inline=False)
    
    await log_channel.send(embed=embed)

    if after.attachments:
        for attachment in after.attachments:
            await log_channel.send(attachment.proxy_url)

@bot.event
async def on_member_update(before, after):
    # 1. --- LOG PENTRU SCHIMBARE ROLURI ---
    if before.roles != after.roles:
        log_channel = await get_log_channel(after.guild, LOG_CHANNELS["mod"])
        if log_channel:
            added_roles = [role.mention for role in after.roles if role not in before.roles]
            removed_roles = [role.mention for role in before.roles if role not in after.roles]

            if added_roles or removed_roles:
                embed = discord.Embed(title="🛡️ Updated Roles", color=discord.Color.purple())
                
                moderator = "Unknown"
                async for entry in after.guild.audit_logs(limit=1, action=discord.AuditLogAction.member_role_update):
                    if entry.target.id == after.id:
                        moderator = entry.user.mention
                        break

                if added_roles:
                    embed.add_field(name="✅ Added Roles", value=", ".join(added_roles))
                if removed_roles:
                    embed.add_field(name="❌ Removed Roles", value=", ".join(removed_roles))
                
                embed.add_field(name="Staff", value=moderator)
                embed.set_footer(text=f"Member: {after.name}")
                await log_channel.send(embed=embed)

    # 2. --- LOG PENTRU TIMEOUT ---
    if before.timed_out_until != after.timed_out_until:
        log_channel = await get_log_channel(after.guild, LOG_CHANNELS["mod"])
        if log_channel:
            embed = discord.Embed(title="⏳ Change Timeout", timestamp=discord.utils.utcnow())
            embed.set_footer(text=f"ID: {after.id}", icon_url=after.display_avatar.url)
            moderator = "Unknown"
            reason = "No reason specified"

            async for entry in after.guild.audit_logs(limit=5, action=discord.AuditLogAction.member_update):
                if entry.target.id == after.id and hasattr(entry.after, 'timed_out_until'):
                    moderator = entry.user.mention
                    reason = entry.reason if entry.reason else reason
                    break

            if after.timed_out_until:
                embed.description = f"**{after.mention}** received a timeout."
                embed.color = discord.Color.orange()
                delta = after.timed_out_until - discord.utils.utcnow()
                minutes = round(delta.total_seconds() / 60)
                embed.add_field(name="Approximate duration", value=f"{minutes} minutes", inline=True)
                embed.add_field(name="Moderated by", value=moderator, inline=True)
                embed.add_field(name="Reason", value=reason, inline=False)
            else:
                embed.description = f"The timeout for **{after.mention}** has been removed."
                embed.color = discord.Color.green()
                embed.add_field(name="Action of", value=moderator)

            await log_channel.send(embed=embed)

    # 3. --- LOG PENTRU NICKNAME ---
    if before.display_name != after.display_name:
        log_channel = await get_log_channel(after.guild, LOG_CHANNELS["names"])
        if log_channel:
            embed_nick = discord.Embed(title="✏️ Nickname Changed", color=discord.Color.blue())
            embed_nick.add_field(name="Member", value=after.mention)
            embed_nick.add_field(name="Old", value=before.display_name)
            embed_nick.add_field(name="New", value=after.display_name)
            await log_channel.send(embed=embed_nick)

    # 4. --- DETECTARE AUTOMATĂ BOOST ---
    if before.premium_since is None and after.premium_since is not None:
        role = after.guild.get_role(ROLE_BOOSTER_ID)
        if role:
            try:
                await after.add_roles(role)
            except Exception as e:
                print(f"Error giving booster role: {e}")

        channel = bot.get_channel(BOOST_CHANNEL_ID)
        if channel:
            await channel.send(content=f"{after.mention} boosted the server!", embed=create_boost_embed(after))

@bot.event
async def on_member_ban(guild, user):
    log_channel = await get_log_channel(guild, LOG_CHANNELS["mod"])
    if not log_channel: return

    moderator = "Unknown"
    reason = "No reason specified"

    async for entry in guild.audit_logs(limit=1, action=discord.AuditLogAction.ban):
        if entry.target.id == user.id:
            moderator = entry.user.mention
            reason = entry.reason if entry.reason else reason
            break

    embed = discord.Embed(title="🔨 Banned Member", color=discord.Color.dark_red())
    embed.add_field(name="User", value=f"{user.name} ({user.id})")
    embed.add_field(name="Staff", value=moderator)
    embed.add_field(name="Reason", value=reason, inline=False)
    await log_channel.send(embed=embed)

@bot.event
async def on_member_unban(guild, user):
    log_channel = await get_log_channel(guild, LOG_CHANNELS["mod"])
    if not log_channel: return

    moderator = "Unknown"
    async for entry in guild.audit_logs(limit=1, action=discord.AuditLogAction.unban):
        if entry.target.id == user.id:
            moderator = entry.user.mention
            break

    embed = discord.Embed(title="🔓 Unbanned Member", color=discord.Color.green())
    embed.add_field(name="User", value=user.name)
    embed.add_field(name="Staff", value=moderator)
    await log_channel.send(embed=embed)

@bot.event
async def on_member_remove(member):
    # --- PARTEA 1: LOG PENTRU STAFF (KICK)
    log_channel = await get_log_channel(member.guild, LOG_CHANNELS["mod"])
    
    if log_channel:
        await asyncio.sleep(1)
        
        async for entry in member.guild.audit_logs(limit=1, action=discord.AuditLogAction.kick):
            now = discord.utils.utcnow()
            if entry.target.id == member.id and (now - entry.created_at).total_seconds() < 10:
                kick_embed = discord.Embed(
                    title="👢 Kicked Member", 
                    color=discord.Color.orange(),
                    timestamp=now
                )
                kick_embed.add_field(name="User", value=f"{member.mention} ({member.id})")
                kick_embed.add_field(name="Staff", value=entry.user.mention)
                kick_embed.add_field(name="Reason", value=entry.reason or "No reason specified", inline=False)
                
                await log_channel.send(embed=kick_embed)

    # --- PARTEA 2: MESAJUL DE GOODBYE
    leave_channel = bot.get_channel(LEAVE_CHANNEL_ID)
    if leave_channel:
        bye_embed = discord.Embed(
            title="GoodBye",
            description=f"{member.mention} has left the server",
            color=0x4B3F64,
            timestamp=discord.utils.utcnow()
        )
        bye_embed.set_image(url="https://cdn.discordapp.com/attachments/1249009555371851886/1439264765330456647/54f6b965ec47a7ec604b5c9bdf0f3f72.gif")
        bye_embed.set_footer(text=f"Left • {member.name}", icon_url=member.display_avatar.url)
        
        await leave_channel.send(embed=bye_embed)

@bot.event
async def on_voice_state_update(member, before, after):
    log_channel = await get_log_channel(member.guild, LOG_CHANNELS["voice"])
    if not log_channel: return

    timestamp = discord.utils.utcnow()
    footer_text = f"ID: {member.id}"

    embed = discord.Embed(timestamp=timestamp)
    embed.set_author(name=member.name, icon_url=member.display_avatar.url)
    embed.set_footer(text=footer_text)

    if before.channel is None and after.channel is not None:
        embed.color = discord.Color.green()
        embed.description = f"{member.mention} **joined voice channel** {after.channel.mention}"

    elif before.channel is not None and after.channel is None:
        embed.color = discord.Color.red()
        embed.description = f"{member.mention} **left voice channel** {before.channel.mention}"

    elif before.channel != after.channel:
        embed.color = discord.Color.blue()
        embed.description = f"{member.mention} **switched voice channels** {before.channel.mention} -> {after.channel.mention}"
    
    else:
        return

    await log_channel.send(embed=embed)

# --- 5. Def & Events

def create_boost_embed(user):
    """Creează embed-ul cu poza membrului în dreapta și diamantul în stânga sus"""
    embed = discord.Embed(
        title="✨ **SERVER BOOSTED** ✨",
        description=f".✧ Thank you so much {user.mention}! ✧.",
        color=0xa45ee5
    )
    embed.set_author(name="New Server Boost!", icon_url=BOOST_ICON)
    embed.add_field(
        name="💜 Benefits :", 
        value=f".✧ You have just got the **<@&{ROLE_BOOSTER_ID}> role**! ✧.", 
        inline=False
    )
    embed.set_thumbnail(url=user.display_avatar.url)
    
    embed.set_footer(text="Eclipsera Community", icon_url=user.guild.icon.url if user.guild.icon else None)
    return embed

@bot.event
async def on_member_join(member):
    u_role = discord.utils.get(member.guild.roles, name="Unverified")
    m_role = discord.utils.get(member.guild.roles, name="Member")

    if u_role:
        await member.add_roles(u_role)
    if m_role:
        await member.add_roles(m_role)

    channel = bot.get_channel(WELCOME_CHANNEL_ID)
    if channel:
        embed = discord.Embed(
            title="Welcome",
            description=f"Hey {member.mention}, Welcome to Eclipsera!\n\n"
                        f"• Follow the rules, avoid problems! <#rules_channel_id>\n\n"
                        f"• Pay attention to the announcements, don't miss important details! <#announcements_id>\n\n"
                        f"• Use the main channel for chat! <#general_id>\n\n"
                        f"• Do you have a problem? Let us know and we'll help you! <#tickets_id>",
                 color=0x4B3F64,
            timestamp=discord.utils.utcnow()
        )
        
        embed.set_thumbnail(url="https://i.imgur.com/5jAaAig.gif")
        embed.set_image(url="https://files.catbox.moe/0wgy7i.gif")
        embed.set_footer(text=f"Joined • {member.name}", icon_url=member.display_avatar.url)
        await channel.send(embed=embed)

async def send_log(embed):
    channel = bot.get_channel(LOG_CHANNEL_ID)
    if channel:
        await channel.send(embed=embed)

async def temp_message(ctx, content, embed=None, delay=5):
    msg = await ctx.send(content=content, embed=embed)
    await asyncio.sleep(delay)
    try:
        await msg.delete()
    except:
        pass

def create_styled_embed(command_name, member, moderator, reason, duration=None):
    embed = discord.Embed(
        color=0x4B3F64,
        timestamp=datetime.now(timezone.utc)
    )
    
    display_name = f"{command_name} : {duration}" if duration else command_name
    
    embed.set_author(
        name=f"{display_name} | {member.name}", 
        icon_url=member.display_avatar.url
    )
    embed.set_thumbnail(url="https://i.imgur.com/5jAaAig.gif")
    
    embed.add_field(name="🟪 User", value=f"{member.mention}", inline=False)
    embed.add_field(name="🛡️ Staff", value=f"{moderator.mention}", inline=False)
    embed.add_field(name="📄 Motiv", value=f"{reason}", inline=False)
    
    embed.set_footer(text=f"ID: {member.id}")
    
    return embed

def parse_duration(duration: str):
    unit = duration[-1].lower() # m, h, d
    try:
        amount = int(duration[:-1])
        if unit == 'm':
            return amount * 60
        elif unit == 'h':
            return amount * 3600
        elif unit == 'd':
            return amount * 86400
        else:
            return None
    except ValueError:
        return None

@bot.event
async def on_ready():
    for v in [TicketInitialView(), CloseTicketView(), PermanentDeleteView(), VerifyView(), ColorView(), PronounsView(), GamesView(), MoviesView(), GiveawayView("",0,"",0,"")]:
        bot.add_view(v)
    await bot.tree.sync()
    print(f'✅ Bot online: {bot.user}')

# --- 6. Commands
@bot.command()
@is_above_bot()
async def testboost(ctx):
    """Comandă de test pentru a vedea cum arată mesajul de boost"""
    channel = bot.get_channel(BOOST_CHANNEL_ID)
    if channel:
        await ctx.send(f"✅ Mesaj trimis pe <#{BOOST_CHANNEL_ID}>", delete_after=3)
        await channel.send(content=f"{ctx.author.mention} boosted the server!", embed=create_boost_embed(ctx.author))
    else:
        await ctx.send("❌ Canalul nu a fost găsit. Verifică ID-ul!")

@bot.command()
@is_above_bot()
async def setup_verify(ctx):
    emb = discord.Embed(
        title="Welcome to Eclipsera",
        description="This server requires you to verify yourself to get access to other channels.\n\n Just click the Verify button",
        color=0x00FF00
    )
    await ctx.send(embed=emb, view=VerifyView())

@bot.command()
@is_above_bot()
async def setup_colors(ctx):
    desc = (
        "**Express yourself by picking a color for your name!**\n\n"
        "Simply click a button below to toggle the corresponding color role. "
        "You can change your color at any time.\n\n"
        f"❤️ <@&{ROLE_RED}>\n"
        f"🧡 <@&{ROLE_ORANGE}>\n"
        f"💛 <@&{ROLE_YELLOW}>\n"
        f"💚 <@&{ROLE_GREEN}>\n"
        f"💙 <@&{ROLE_BLUE}>\n"
        f"💜 <@&{ROLE_PURPLE}>\n"
        f"🩷 <@&{ROLE_PINK}>\n"
        f"🤍 <@&{ROLE_WHITE}>\n"
        f"🩶 <@&{ROLE_GRAY}>\n"
        f"🖤 <@&{ROLE_BLACK}>\n\n"
        "**Tap a button below to receive your desired role!**"
    )
    embed = discord.Embed(
        title="COLOR ROLES", 
        description=desc, 
        color=0x4B3F64
    )
    await ctx.send(embed=embed, view=ColorView())

@bot.command()
@is_above_bot()
async def setup_pronouns(ctx):
    desc = (
        "**Help us build a respectful community!** ✨\n\n"
        "Select your preferred pronouns below to let others know how to "
        "address you correctly and make communication easier for everyone.\n\n"
        f"💙 <@&{ROLE_HE_HIM}>\n"
        f"🩷 <@&{ROLE_SHE_HER}>\n"
        f"💜 <@&{ROLE_SHE_THEY}>\n"
        f"🩶 <@&{ROLE_HE_THEY}>\n"
        f"🤍 <@&{ROLE_THEY_THEM}>\n\n"
        "**Click the button that best represents you to receive the role!**"
    )
    embed = discord.Embed(
        title="PRONOUNS ROLES", 
        description=desc,
        color=0x4B3F64
    )
    await ctx.send(embed=embed, view=PronounsView())

@bot.command()
@is_above_bot()
async def setup_games(ctx):
    desc = (
        "**Never miss a freebie again!** 🎁\n\n"
        "By picking up this role, you will be mentioned whenever a new **Free Game** "
        "is available on platforms like Epic Games or Steam\n\n"
        f"🎮 <@&{ROLE_VIDEO_GAMES}>\n\n"
        "**Click the button below to get the role and start receiving notifications!**"
    )
    embed = discord.Embed(
        title="FREE GAMES ROLE", 
        description=desc, 
        color=0x4B3F64
    )
    await ctx.send(embed=embed, view=GamesView())

@bot.command()
@is_above_bot()
async def setup_movies(ctx):
    desc = (
        "**Grab your popcorn!** 🍿\n\n"
        "By picking up this role, you will be mentioned whenever we host a "
        "**Movie Night** or start a watch-party here on the server.\n\n"
        f"🎬 <@&{ROLE_MOVIES_ID}>\n\n"
        "**Click the button below to get the role and join the next screening!**"
    )
    embed = discord.Embed(
        title="MOVIE NIGHT ROLE", 
        description=desc, 
        color=0x4B3F64
    )
    await ctx.send(embed=embed, view=MoviesView())

@bot.command()
@is_above_bot()
async def setup_tickets(ctx):
    emb = discord.Embed(
        title="Support Tickets",
        description="To create a ticket click the button below. \n\n ‼️Warning: Troll tickets cause sanctions ‼️",
        color=0x4B3F64)
    await ctx.send(embed=emb, view=TicketInitialView())

@bot.tree.command(name="gstart", description="Quick start giveaway")
@is_above_bot()
async def gstart(interaction: discord.Interaction, duration: str, winners: int, prize: str):
    seconds = 60
    if 'm' in duration: seconds = int(duration.replace('m','')) * 60
    elif 'h' in duration: seconds = int(duration.replace('h','')) * 3600
    await start_giveaway(interaction, seconds, winners, prize)

@bot.tree.command(name="gdelete", description="Delete a giveaway")
@is_above_bot()
async def gdelete(interaction: discord.Interaction, message_id: str):
    try:
        msg = await interaction.channel.fetch_message(int(message_id))
        await msg.delete()
        await interaction.response.send_message("Giveaway deleted!", ephemeral=True)
    except:
        await interaction.response.send_message("ID invalid.", ephemeral=True)

@bot.tree.command(name="gcreate", description="Panel create giveaway")
@is_above_bot()
async def gcreate(interaction: discord.Interaction):
    await interaction.response.send_modal(GiveawayModal())

async def get_log_channel(guild, name):
    return discord.utils.get(guild.text_channels, name=name)

@bot.command()
@is_above_bot()
async def setup_logs(ctx):
    staff_role = discord.utils.get(ctx.guild.roles, name="Staff") 
    
    overwrites = {
        ctx.guild.default_role: discord.PermissionOverwrite(view_channel=False),
        ctx.guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True),
    }
    
    if staff_role:
        overwrites[staff_role] = discord.PermissionOverwrite(view_channel=True, send_messages=False)

    category = await ctx.guild.create_category("📊 SISTEM LOGS", overwrites=overwrites)
    
    for key, name in LOG_CHANNELS.items():
        await ctx.guild.create_text_channel(name, category=category)
    
    await ctx.send(f"✅ Channels have been created! Access has been granted to the roles: {staff_role.mention if staff_role else '@everyone (I could not find the Staff role.)'}")

# 7. Moderation Commands
@bot.command()
@is_above_bot()
async def cmute(ctx, member: discord.Member, time: str, *, reason="No Reason"):
    seconds = parse_duration(time)
    
    if seconds is None:
        await ctx.send("⚠️ **Incorrect format!** Please use the format: `10m` (minutes), `2h` (hours) or `1d` (days).")
        return

    mute_role = discord.utils.get(ctx.guild.roles, name="Muted")
    
    if not mute_role:
        await ctx.send("❌ Error: No role named **'Muted'** was found. Please create it.")
        return

    try:
        await member.add_roles(mute_role, reason=f"Chat Mute by {ctx.author}: {reason}")
        
        embed = create_styled_embed("Chat Mute", member, ctx.author, reason, time)
        await send_log(embed)
        await ctx.send(f"🤐 **{member.name}** received mute for **{time}**.")

        await asyncio.sleep(seconds)

        if mute_role in member.roles:
            await member.remove_roles(mute_role, reason="Mute time has expired.")

    except Exception as e:
        await ctx.send(f"An error occurred: {e}")

@cmute.error
async def cmute_error(ctx, error):
    if isinstance(error, commands.MissingRequiredArgument):
        await ctx.send("⚠️ **Correct usage:** `#cmute @user <time> [reason]`\nExample: `#cmute @name 10m for spam`")

@bot.command()
@is_above_bot()
async def vmute(ctx, member: discord.Member, time: str, *, reason="No Reason"):
    seconds = parse_duration(time)
    
    if seconds is None:
        await ctx.send("⚠️ **Incorrect format!** Please use the format: `10m`, `2h` or `1d`.", delete_after=7)
        return

    if member.voice is None:
        await ctx.send(f"❌ **{member.display_name}** not connected to a voice channel.")
        return

    try:
        await member.edit(mute=True, reason=f"Voice Mute by {ctx.author}: {reason}")
        
        embed = create_styled_embed("Voice Mute", member, ctx.author, reason, time)
        await send_log(embed)
        await ctx.send(f"🎙️ **{member.name}** received a voice mute for **{time}**.")

        await asyncio.sleep(seconds)

        if member.voice:
            await member.edit(mute=False, reason="Voice mute time has expired.")
            
    except discord.Forbidden:
        await ctx.send("❌ I don't have permission to mute the voice (check the bot's permissions).")
    except Exception as e:
        await ctx.send(f"An error occurred: {e}")

@vmute.error
async def vmute_error(ctx, error):
    if isinstance(error, commands.MissingRequiredArgument):
        await ctx.send("⚠️ **Correct usage:** `#vmute @user <time> [reason]`\nExample: `#vmute @name 30m noise`", delete_after=7)

@bot.command()
@is_above_bot()
async def timeout(ctx, member: discord.Member, duration: str, *, reason="No Reason"):
    minutes = 0
    if duration.endswith("m"):
        try: minutes = int(duration[:-1])
        except: minutes = 0
    elif duration.endswith("h"):
        try: minutes = int(duration[:-1]) * 60
        except: minutes = 0

    if minutes <= 0:
        await ctx.send(f"❌ **Error:** Invalid format! Use `10m` or `1h`.", delete_after=7)
        return

    try:
        until = discord.utils.utcnow() + timedelta(minutes=minutes)
        await member.timeout(until, reason=reason)
        
        embed = create_styled_embed("Timeout", member, ctx.author, reason, duration)
        
        await send_log(embed)
        await ctx.send(f"⏳ **{member.display_name}** received a timeout : **{duration}**.", delete_after=7)

    except Exception as e:
        print(f"Unexpected error: {e}")
        await ctx.send(f"❌ An error occurred while processing the order.", delete_after=7)

@bot.command()
@is_above_bot()
async def warn(ctx, member: discord.Member, *, reason="No Reason"):
    embed_log = create_styled_embed("Warn", member, ctx.author, reason)
    await send_log(embed_log)
    
    await ctx.send(f"⚠️ **{member.mention}** You have been warned.", delete_after=5)
    
    embed_dm = discord.Embed(
        title="⚠️ YOU GOT WARNED ⚠️",
        description=f"Be careful, you received a warn on the **{ctx.guild.name}** server.\n**Reason:** {reason}",
        color=0xffcc00
    )
    if ctx.guild.icon:
        embed_dm.set_thumbnail(url=ctx.guild.icon.url)

    try:
        await member.send(embed=embed_dm)
    except discord.Forbidden:
        await ctx.send(f"I couldn't send DM to {member.name} (his private messages are turned off).", delete_after=5)

@bot.command()
@is_above_bot()
async def untimeout(ctx, member: discord.Member, *, reason="No Reason"):
    try:
        await member.timeout(None, reason=reason)
        
        embed = create_styled_embed("Untimeout", member, ctx.author, reason)
        
        await send_log(embed)
        await ctx.send(f"✅ Timeout removed for **{member.display_name}**.", delete_after=7)
    except Exception as e:
        await ctx.send(f"❌ Untimeout error: {e}", delete_after=7)

@bot.command()
@is_above_bot()
async def kick(ctx, member: discord.Member, *, reason="No Reason"):
    embed = create_styled_embed("Kick", member, ctx.author, reason)
    await member.kick(reason=reason)
    await send_log(embed)
    await ctx.send(f"👢 **{member.name}** got kicked.")

@bot.command()
@is_above_bot()
async def ban(ctx, member: discord.Member, *, reason="No Reason"):
    embed = create_styled_embed("Ban", member, ctx.author, reason)
    await member.ban(reason=reason)
    await send_log(embed)
    await ctx.send(f"🔨 **{member.name}** was banned.")

@bot.command()
@is_above_bot()
async def unban(ctx, user_input, *, reason):
    banned_users = [entry async for entry in ctx.guild.bans()]
    user_to_unban = None
    
    for ban_entry in banned_users:
        user = ban_entry.user
        if str(user.id) == user_input or f"{user.name}#{user.discriminator}" == user_input or user.name == user_input:
            user_to_unban = user
            break

    if user_to_unban is None:
        await ctx.send(f"❌ User **{user_input}** was not found in the ban list.")
        return

    try:
        await ctx.guild.unban(user_to_unban, reason=f"Unbanned by {ctx.author}: {reason}")
        embed = create_styled_embed("Unban", user_to_unban, ctx.author, reason)
        await send_log(embed)
        
        await ctx.send(f" ✅ **{user_to_unban.name}** has been unbanned for: *{reason}*")
        
    except discord.Forbidden:
        await ctx.send("❌ I don't have permission to unban (check the bot's role hierarchy).")

@unban.error
async def unban_error(ctx, error):
    if isinstance(error, commands.MissingRequiredArgument):
        await ctx.send("⚠️ **Incorrect format!** Use: `#unban <ID/Name> <Reason>`")

@bot.command()
@is_above_bot()
async def cunmute(ctx, member: discord.Member):
    await ctx.channel.set_permissions(member, overwrite=None)
    
    embed = create_styled_embed("Chat Unmute", member, ctx.author, "High restriction")
    await send_log(embed)
    
    await temp_message(ctx, f"🔊 **{member.name}** can write again on this channels.")

@bot.command()
@is_above_bot()
async def vunmute(ctx, member: discord.Member):
    await member.edit(mute=False)
    
    embed = create_styled_embed("Voice Unmute", member, ctx.author, "High restriction")
    await send_log(embed)
    
    await temp_message(ctx, f"🎙️ **{member.name}** received a unmute.")

keep_alive()

token = os.getenv("DISCORD_TOKEN")

if token:
    bot.run(token)
else:
    print("EROARE: Nu am găsit variabila DISCORD_TOKEN!")