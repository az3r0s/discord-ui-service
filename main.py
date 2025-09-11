"""
Discord UI Service - Commands, VIP Management, User Interactions
Optimized for Railway deployment (FREE tier)
No Telegram or MT5 dependencies - Pure Discord functionality
"""

import discord
from discord.ext import commands
import asyncio
import logging
import json
import os
from typing import Dict, Any, Optional
import psutil
import time
from datetime import datetime

# Import shared utilities (embedded for Railway deployment)
import sys
import os
from dataclasses import dataclass
from enum import Enum

class ServiceType(Enum):
    DISCORD_UI = "discord-ui"
    DISCORD_FORWARDER = "discord-forwarder"  
    COPY_TRADING = "copy-trading"

@dataclass
class ServiceConfig:
    """Shared configuration for all services"""
    # Discord
    discord_token: str
    discord_guild_id: str
    signals_channel_id: str
    vip_analysis_channel_id: str
    
    # Feature Flags
    enable_vip_tickets: bool = True
    enable_monthly_payment: bool = True
    enable_ib_linking: bool = True
    enable_analysis_routing: bool = True
    enable_performance_monitoring: bool = True
    
    @classmethod
    def from_env(cls) -> 'ServiceConfig':
        """Load configuration from environment variables"""
        return cls(
            # Discord
            discord_token=os.getenv('DISCORD_TOKEN', ''),
            discord_guild_id=os.getenv('DISCORD_GUILD_ID', ''),
            signals_channel_id=os.getenv('SIGNALS_CHANNEL_ID', ''),
            vip_analysis_channel_id=os.getenv('VIP_ANALYSIS_CHANNEL_ID', ''),
            
            # Feature Flags
            enable_vip_tickets=os.getenv('ENABLE_VIP_TICKETS', 'true').lower() == 'true',
            enable_monthly_payment=os.getenv('ENABLE_MONTHLY_PAYMENT', 'true').lower() == 'true',
            enable_ib_linking=os.getenv('ENABLE_IB_LINKING', 'true').lower() == 'true',
            enable_analysis_routing=os.getenv('ENABLE_ANALYSIS_ROUTING', 'true').lower() == 'true',
            enable_performance_monitoring=os.getenv('ENABLE_PERFORMANCE_MONITORING', 'true').lower() == 'true',
        )

def setup_logging(service_type: ServiceType, log_level: str = "INFO") -> logging.Logger:
    """Setup logging for a specific service"""
    
    # Create service-specific logger
    logger = logging.getLogger(f"discord-bot.{service_type.value}")
    
    # Set log level
    logger.setLevel(getattr(logging, log_level.upper()))
    
    # Create formatter
    formatter = logging.Formatter(
        f'%(asctime)s - {service_type.value} - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Create console handler
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # Prevent duplicate logs
    logger.propagate = False
    
    return logger

async def health_check(service_type: ServiceType):
    """Generic health check for any service"""
    import psutil
    import time
    
    return {
        "service": service_type.value,
        "status": "healthy",
        "timestamp": time.time(),
        "memory_usage": psutil.virtual_memory().percent,
        "cpu_usage": psutil.cpu_percent(interval=1),
        "uptime": time.time() - psutil.boot_time()
    }

# Setup logging
logger = setup_logging(ServiceType.DISCORD_UI)

# Load configuration
config = ServiceConfig.from_env()

# Bot setup
intents = discord.Intents.default()
intents.message_content = True
intents.guilds = True
intents.members = True

bot = commands.Bot(command_prefix='!', intents=intents)

# VIP Settings Storage (in production, use a database)
vip_settings = {
    "vip_tickets_enabled": config.enable_vip_tickets,
    "monthly_payment_enabled": config.enable_monthly_payment,
    "ib_linking_enabled": config.enable_ib_linking
}

class VIPPaymentView(discord.ui.View):
    """VIP upgrade payment options view with dynamic buttons"""
    
    def __init__(self):
        super().__init__(timeout=300)
        self.update_buttons()
    
    def update_buttons(self):
        """Update buttons based on current settings"""
        self.clear_items()
        
        if vip_settings["monthly_payment_enabled"]:
            self.add_item(MonthlyPaymentButton())
        
        if vip_settings["ib_linking_enabled"]:
            self.add_item(IBLinkingButton())

class MonthlyPaymentButton(discord.ui.Button):
    def __init__(self):
        super().__init__(
            label="💳 Monthly Payment ($99/month)",
            style=discord.ButtonStyle.primary,
            custom_id="monthly_payment"
        )
    
    async def callback(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="💳 Monthly VIP Payment",
            description="Thank you for choosing monthly VIP access!",
            color=0x00ff00
        )
        embed.add_field(
            name="Payment Details",
            value="• **Cost:** $99/month\n• **Billing:** Automatic monthly\n• **Access:** Immediate upon payment",
            inline=False
        )
        embed.add_field(
            name="Next Steps",
            value="1. Complete payment via provided link\n2. Screenshot confirmation\n3. Wait for role assignment",
            inline=False
        )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)

class IBLinkingButton(discord.ui.Button):
    def __init__(self):
        super().__init__(
            label="🏦 IB Account Linking",
            style=discord.ButtonStyle.secondary,
            custom_id="ib_linking"
        )
    
    async def callback(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="🏦 IB Account Linking",
            description="Link your IB account for VIP access!",
            color=0x0099ff
        )
        embed.add_field(
            name="Requirements",
            value="• Active IB account\n• Minimum $10,000 balance\n• Account verification",
            inline=False
        )
        embed.add_field(
            name="Benefits",
            value="• Free VIP access\n• No monthly fees\n• Direct copy trading",
            inline=False
        )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)

class TicketView(discord.ui.View):
    """Main ticket view with Open Ticket button"""
    
    def __init__(self):
        super().__init__(timeout=None)  # Persistent view
    
    @discord.ui.button(
        label="🎫 Open Ticket",
        style=discord.ButtonStyle.primary,
        custom_id="open_ticket"
    )
    async def open_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Handle ticket creation"""
        try:
            await self.create_ticket(interaction)
        except Exception as e:
            logger.error(f"Error creating ticket: {e}")
            await interaction.response.send_message(
                "❌ Failed to create ticket. Please try again or contact an administrator.",
                ephemeral=True
            )
    
    async def create_ticket(self, interaction: discord.Interaction):
        """Create a new ticket channel"""
        guild = interaction.guild
        user = interaction.user
        
        if not guild:
            await interaction.response.send_message(
                "❌ This command can only be used in a server.",
                ephemeral=True
            )
            return
        
        # Check if user already has a ticket
        existing_ticket = discord.utils.get(
            guild.channels,
            name=f"ticket-{user.name.lower()}"
        )
        
        if existing_ticket:
            await interaction.response.send_message(
                f"❌ You already have an open ticket: {existing_ticket.mention}",
                ephemeral=True
            )
            return
        
        # Create ticket category if it doesn't exist
        ticket_category = discord.utils.get(guild.categories, name="🎫 Tickets")
        if not ticket_category:
            ticket_category = await guild.create_category("🎫 Tickets")
        
        # Set up permissions for the ticket channel
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False),
            user: discord.PermissionOverwrite(
                read_messages=True,
                send_messages=True,
                read_message_history=True
            ),
            guild.me: discord.PermissionOverwrite(
                read_messages=True,
                send_messages=True,
                manage_messages=True,
                read_message_history=True
            )
        }
        
        # Add staff role permissions if it exists
        staff_role = discord.utils.get(guild.roles, name="Staff") or discord.utils.get(guild.roles, name="Admin")
        if staff_role:
            overwrites[staff_role] = discord.PermissionOverwrite(
                read_messages=True,
                send_messages=True,
                manage_messages=True,
                read_message_history=True
            )
        
        # Create the ticket channel
        ticket_channel = await guild.create_text_channel(
            f"ticket-{user.name.lower()}",
            category=ticket_category,
            overwrites=overwrites,
            topic=f"Ticket opened by {user} ({user.id})"
        )
        
        # Create welcome embed for the ticket
        embed = discord.Embed(
            title="🎫 Support Ticket",
            description=f"Welcome {user.mention}! Your ticket has been created.",
            color=0x00ff00
        )
        embed.add_field(
            name="📝 How to use this ticket:",
            value="• Describe your issue or question\n• Wait for staff response\n• Use the 🔒 button to close when resolved",
            inline=False
        )
        embed.add_field(
            name="⏰ Response Time:",
            value="Staff typically respond within 1-24 hours",
            inline=False
        )
        embed.set_footer(text=f"Ticket created at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Create ticket management view
        ticket_management_view = TicketManagementView(user.id)
        
        # Send the welcome message
        await ticket_channel.send(
            content=f"{user.mention}",
            embed=embed,
            view=ticket_management_view
        )
        
        # Respond to the original interaction
        await interaction.response.send_message(
            f"✅ Ticket created successfully! Please check {ticket_channel.mention}",
            ephemeral=True
        )
        
        logger.info(f"Ticket created: {ticket_channel.name} for user {user} ({user.id})")

class TicketManagementView(discord.ui.View):
    """View for managing an individual ticket"""
    
    def __init__(self, ticket_owner_id: int):
        super().__init__(timeout=None)
        self.ticket_owner_id = ticket_owner_id
    
    @discord.ui.button(
        label="🔒 Close Ticket",
        style=discord.ButtonStyle.danger,
        custom_id="close_ticket"
    )
    async def close_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Close the ticket channel"""
        try:
            user = interaction.user
            channel = interaction.channel
            
            if not isinstance(channel, discord.TextChannel):
                await interaction.response.send_message(
                    "❌ This command can only be used in a text channel.",
                    ephemeral=True
                )
                return
            
            # Check if user has permission to close (ticket owner or staff)
            is_ticket_owner = user.id == self.ticket_owner_id
            is_staff = False
            
            # Check if user is a Member (guild user) and has staff roles
            if isinstance(user, discord.Member):
                is_staff = any(role.name.lower() in ['staff', 'admin', 'moderator'] for role in user.roles)
            
            if not (is_ticket_owner or is_staff):
                await interaction.response.send_message(
                    "❌ You don't have permission to close this ticket.",
                    ephemeral=True
                )
                return
            
            # Create closing confirmation embed
            embed = discord.Embed(
                title="🔒 Ticket Closing",
                description=f"This ticket will be closed in 10 seconds...",
                color=0xff9900
            )
            embed.add_field(
                name="Closed by:",
                value=f"{user.mention} ({user})",
                inline=False
            )
            embed.set_footer(text="Thank you for using our support system!")
            
            await interaction.response.send_message(embed=embed)
            
            # Wait 10 seconds then delete the channel
            await asyncio.sleep(10)
            await channel.delete()
            
            logger.info(f"Ticket closed: {channel.name} by {user} ({user.id})")
            
        except Exception as e:
            logger.error(f"Error closing ticket: {e}")
            try:
                await interaction.followup.send(
                    "❌ Failed to close ticket. Please contact an administrator.",
                    ephemeral=True
                )
            except:
                pass
    
    @discord.ui.button(
        label="📌 Add Staff",
        style=discord.ButtonStyle.secondary,
        custom_id="add_staff"
    )
    async def add_staff(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Add additional staff members to the ticket"""
        try:
            user = interaction.user
            
            # Check if user has permission (staff only)
            is_staff = False
            if isinstance(user, discord.Member):
                is_staff = any(role.name.lower() in ['staff', 'admin', 'moderator'] for role in user.roles)
            
            if not is_staff:
                await interaction.response.send_message(
                    "❌ Only staff members can add additional staff to tickets.",
                    ephemeral=True
                )
                return
            
            await interaction.response.send_message(
                "📌 To add staff members, mention them in the chat or ask an administrator to modify channel permissions.",
                ephemeral=True
            )
            
        except Exception as e:
            logger.error(f"Error in add_staff: {e}")
            await interaction.response.send_message(
                "❌ An error occurred. Please contact an administrator.",
                ephemeral=True
            )

@bot.event
async def on_ready():
    """Bot startup event"""
    logger.info(f'Discord UI Service started as {bot.user}')
    logger.info(f'Connected to {len(bot.guilds)} guilds')
    
    # Update VIP buttons in existing tickets if needed
    try:
        await update_existing_vip_tickets()
    except Exception as e:
        logger.error(f"Error updating existing tickets: {e}")

async def update_existing_vip_tickets():
    """Update existing VIP tickets with current button configuration"""
    # This would scan for existing VIP upgrade messages and update them
    # Implementation depends on how you track existing tickets
    pass

# VIP Management Commands
@bot.command()
async def toggle_vip_tickets(ctx):
    """Toggle VIP upgrade tickets on/off"""
    if not ctx.author.guild_permissions.administrator:
        await ctx.send("❌ Only administrators can toggle VIP tickets.")
        return
    
    try:
        vip_settings["vip_tickets_enabled"] = not vip_settings["vip_tickets_enabled"]
        status = "enabled" if vip_settings["vip_tickets_enabled"] else "disabled"
        
        embed = discord.Embed(
            title="🎫 VIP Tickets Toggle",
            description=f"VIP upgrade tickets have been **{status}**",
            color=0x00ff00 if vip_settings["vip_tickets_enabled"] else 0xff0000
        )
        
        await ctx.send(embed=embed)
        logger.info(f"VIP tickets {status} by {ctx.author}")
        
    except Exception as e:
        await ctx.send(f"❌ Error toggling VIP tickets: {str(e)}")
        logger.error(f"Error in toggle_vip_tickets: {e}")

@bot.command()
async def toggle_monthly_payment(ctx):
    """Toggle monthly payment option for VIP upgrades"""
    if not ctx.author.guild_permissions.administrator:
        await ctx.send("❌ Only administrators can toggle payment options.")
        return
    
    try:
        vip_settings["monthly_payment_enabled"] = not vip_settings["monthly_payment_enabled"]
        status = "enabled" if vip_settings["monthly_payment_enabled"] else "disabled"
        
        embed = discord.Embed(
            title="💳 Monthly Payment Toggle",
            description=f"Monthly payment option has been **{status}**",
            color=0x00ff00 if vip_settings["monthly_payment_enabled"] else 0xff0000
        )
        
        await ctx.send(embed=embed)
        logger.info(f"Monthly payment {status} by {ctx.author}")
        
    except Exception as e:
        await ctx.send(f"❌ Error toggling monthly payment: {str(e)}")
        logger.error(f"Error in toggle_monthly_payment: {e}")

@bot.command()
async def toggle_ib_linking(ctx):
    """Toggle IB account linking option for VIP upgrades"""
    if not ctx.author.guild_permissions.administrator:
        await ctx.send("❌ Only administrators can toggle IB linking.")
        return
    
    try:
        vip_settings["ib_linking_enabled"] = not vip_settings["ib_linking_enabled"]
        status = "enabled" if vip_settings["ib_linking_enabled"] else "disabled"
        
        embed = discord.Embed(
            title="🏦 IB Linking Toggle",
            description=f"IB account linking option has been **{status}**",
            color=0x00ff00 if vip_settings["ib_linking_enabled"] else 0xff0000
        )
        
        await ctx.send(embed=embed)
        logger.info(f"IB linking {status} by {ctx.author}")
        
    except Exception as e:
        await ctx.send(f"❌ Error toggling IB linking: {str(e)}")
        logger.error(f"Error in toggle_ib_linking: {e}")

@bot.command()
async def vip_maintenance_status(ctx):
    """Show current VIP maintenance settings"""
    if not ctx.author.guild_permissions.administrator:
        await ctx.send("❌ Only administrators can view VIP maintenance status.")
        return
    
    try:
        embed = discord.Embed(
            title="🔧 VIP Maintenance Status",
            description="Current VIP system configuration",
            color=0x2ecc71
        )
        
        # VIP Tickets Status
        tickets_status = "🟢 Enabled" if vip_settings["vip_tickets_enabled"] else "🔴 Disabled"
        embed.add_field(
            name="🎫 VIP Tickets",
            value=tickets_status,
            inline=True
        )
        
        # Monthly Payment Status
        monthly_status = "🟢 Enabled" if vip_settings["monthly_payment_enabled"] else "🔴 Disabled"
        embed.add_field(
            name="💳 Monthly Payment",
            value=monthly_status,
            inline=True
        )
        
        # IB Linking Status
        ib_status = "🟢 Enabled" if vip_settings["ib_linking_enabled"] else "🔴 Disabled"
        embed.add_field(
            name="🏦 IB Linking",
            value=ib_status,
            inline=True
        )
        
        # Active Options Count
        active_options = sum([
            vip_settings["monthly_payment_enabled"],
            vip_settings["ib_linking_enabled"]
        ])
        
        embed.add_field(
            name="📊 Summary",
            value=f"• **Active Payment Options:** {active_options}/2\n" +
                  f"• **VIP System:** {'🟢 Operational' if vip_settings['vip_tickets_enabled'] else '🔴 Offline'}\n" +
                  f"• **Last Updated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            inline=False
        )
        
        await ctx.send(embed=embed)
        
    except Exception as e:
        await ctx.send(f"❌ Error checking VIP maintenance status: {str(e)}")
        logger.error(f"Error in vip_maintenance_status: {e}")

@bot.command()
async def create_vip_upgrade(ctx):
    """Create a VIP upgrade ticket (for testing)"""
    if not ctx.author.guild_permissions.administrator:
        await ctx.send("❌ Only administrators can create VIP upgrade tickets.")
        return
    
    if not vip_settings["vip_tickets_enabled"]:
        await ctx.send("❌ VIP tickets are currently disabled.")
        return
    
    try:
        embed = discord.Embed(
            title="⭐ VIP Upgrade Available",
            description="Choose your preferred VIP upgrade method:",
            color=0xffd700
        )
        
        embed.add_field(
            name="🎯 VIP Benefits",
            value="• Exclusive trading signals\n• Priority support\n• Advanced analytics\n• Private Discord channels",
            inline=False
        )
        
        # Check if any payment options are enabled
        if not vip_settings["monthly_payment_enabled"] and not vip_settings["ib_linking_enabled"]:
            embed.add_field(
                name="⚠️ No Payment Options",
                value="No payment options are currently enabled. Contact an administrator.",
                inline=False
            )
            await ctx.send(embed=embed)
            return
        
        view = VIPPaymentView()
        await ctx.send(embed=embed, view=view)
        
    except Exception as e:
        await ctx.send(f"❌ Error creating VIP upgrade: {str(e)}")
        logger.error(f"Error in create_vip_upgrade: {e}")

# Server Management Commands
@bot.command()
async def server_optimization_guide(ctx):
    """Display server optimization recommendations"""
    if not ctx.author.guild_permissions.administrator:
        await ctx.send("❌ Only administrators can view server optimization guide.")
        return
    
    try:
        embed = discord.Embed(
            title="🚀 Server Optimization Guide",
            description="Hosting recommendations for copy trading bot deployment",
            color=0x3498db
        )
        
        # Phase 1 recommendations
        embed.add_field(
            name="📊 Phase 1: Initial Deployment (5 accounts)",
            value="""**Recommended Setup:**
• **Platform:** Vultr High Frequency
• **Specs:** 4 vCPU, 8GB RAM, 128GB SSD
• **Cost:** $48/month
• **OS:** Windows Server 2019/2022
• **Location:** Near your broker's servers""",
            inline=False
        )
        
        embed.add_field(
            name="⚡ Performance Optimizations",
            value="""• High Performance power mode
• Network TCP optimizations
• 4GB fixed page file
• MT5 memory limits
• Python 3.11+ with asyncio""",
            inline=False
        )
        
        embed.add_field(
            name="📈 Scaling Roadmap",
            value="""**Phase 2:** 15 accounts → 8 vCPU, 16GB ($96/month)
**Phase 3:** 30 accounts → 12 vCPU, 24GB ($192/month)
**Phase 4:** 50+ accounts → 16 vCPU, 32GB ($384/month)""",
            inline=False
        )
        
        embed.add_field(
            name="🔧 Next Steps",
            value="Use `!check_server_readiness` to validate your current setup\nUse `!scaling_roadmap` for detailed scaling guidance",
            inline=False
        )
        
        await ctx.send(embed=embed)
        
    except Exception as e:
        await ctx.send(f"❌ Error displaying server guide: {str(e)}")
        logger.error(f"Error in server_optimization_guide: {e}")

@bot.command()
async def check_server_readiness(ctx):
    """Check if current server is ready for production deployment"""
    if not ctx.author.guild_permissions.administrator:
        await ctx.send("❌ Only administrators can check server readiness.")
        return
    
    try:
        # Get system stats
        memory = psutil.virtual_memory()
        cpu_count = psutil.cpu_count()
        cpu_percent = psutil.cpu_percent(interval=1)
        
        embed = discord.Embed(
            title="🔍 Server Readiness Check",
            description="Current system analysis for production deployment",
            color=0x2ecc71
        )
        
        # System specs
        embed.add_field(
            name="💻 Current System",
            value=f"• **CPU Cores:** {cpu_count}\n" +
                  f"• **Total RAM:** {memory.total / (1024**3):.1f}GB\n" +
                  f"• **Available RAM:** {memory.available / (1024**3):.1f}GB\n" +
                  f"• **CPU Usage:** {cpu_percent}%",
            inline=True
        )
        
        # Readiness assessment
        ready_for_phase1 = (cpu_count is not None and cpu_count >= 4) and memory.total >= 7 * (1024**3)  # 7GB minimum
        ready_for_phase2 = (cpu_count is not None and cpu_count >= 8) and memory.total >= 15 * (1024**3)  # 15GB minimum
        
        if ready_for_phase2:
            readiness = "🟢 Ready for Phase 2+ (15+ accounts)"
            color = 0x00ff00
        elif ready_for_phase1:
            readiness = "🟡 Ready for Phase 1 (5 accounts)"
            color = 0xffff00
        else:
            readiness = "🔴 Insufficient for production"
            color = 0xff0000
        
        embed.color = color
        embed.add_field(
            name="📊 Readiness Status",
            value=readiness,
            inline=True
        )
        
        # Recommendations
        if not ready_for_phase1:
            recommendations = "• Upgrade to minimum 4 vCPU, 8GB RAM\n• Consider Vultr High Frequency"
        elif not ready_for_phase2:
            recommendations = "• Current setup good for 5 accounts\n• Monitor CPU/memory usage\n• Plan Phase 2 upgrade"
        else:
            recommendations = "• System ready for production\n• Consider load testing\n• Monitor performance metrics"
        
        embed.add_field(
            name="💡 Recommendations",
            value=recommendations,
            inline=False
        )
        
        await ctx.send(embed=embed)
        
    except Exception as e:
        await ctx.send(f"❌ Error checking server readiness: {str(e)}")
        logger.error(f"Error in check_server_readiness: {e}")

@bot.command()
async def scaling_roadmap(ctx):
    """Show the scaling roadmap from 5 to 50+ accounts"""
    if not ctx.author.guild_permissions.administrator:
        await ctx.send("❌ Only administrators can view scaling roadmap.")
        return
    
    try:
        embed = discord.Embed(
            title="📈 Copy Trading Scaling Roadmap",
            description="Strategic scaling plan from 5 to 50+ accounts",
            color=0x2ecc71
        )
        
        # Phase 1
        embed.add_field(
            name="📊 Phase 1: Initial Testing 🟢 Current Phase",
            value="""**Target:** 5 accounts
**Server:** Vultr 4 vCPU, 8GB RAM
**Cost:** $48/month
**Duration:** 2-4 weeks
**Goals:** 
• Validate system stability
• Test signal accuracy
• Establish baseline performance
• Refine risk management""",
            inline=False
        )
        
        # Phase 2
        embed.add_field(
            name="📈 Phase 2: Growth Testing 🟡 Next Phase",
            value="""**Target:** 15 accounts
**Server:** Vultr 8 vCPU, 16GB RAM
**Cost:** $96/month
**Duration:** 4-6 weeks
**Scaling Triggers:** 
• CPU usage >60% consistently
• Memory usage >75%
• All Phase 1 accounts profitable""",
            inline=False
        )
        
        # Financial projections
        embed.add_field(
            name="💰 Financial Planning",
            value="""**Monthly Hosting Costs:**
Phase 1: $48 (5 accounts)
Phase 2: $96 (15 accounts)
Phase 3: $192 (30 accounts)
Phase 4: $384+ (50+ accounts)

**ROI Target:** 10x hosting cost minimum""",
            inline=True
        )
        
        embed.set_footer(text="Use !server_optimization_guide for detailed technical specifications")
        await ctx.send(embed=embed)
        
    except Exception as e:
        await ctx.send(f"❌ Error showing scaling roadmap: {str(e)}")
        logger.error(f"Error in scaling_roadmap: {e}")

# Performance Testing Commands (UI side - no actual MT5 testing)
@bot.command()
async def layered_performance_test(ctx, account_count: int = 5):
    """Simulate performance test for specified number of accounts"""
    if not ctx.author.guild_permissions.administrator:
        await ctx.send("❌ Only administrators can run performance tests.")
        return
    
    if account_count < 1 or account_count > 100:
        await ctx.send("❌ Account count must be between 1 and 100.")
        return
    
    try:
        embed = discord.Embed(
            title="🧪 Performance Test Simulation",
            description=f"Simulating system performance with {account_count} accounts",
            color=0xf39c12
        )
        
        # Get current system stats
        memory = psutil.virtual_memory()
        cpu_count = psutil.cpu_count()
        
        # Estimate resource usage
        estimated_memory_per_account = 200  # MB per account
        estimated_cpu_per_account = 5  # % per account
        
        total_memory_needed = account_count * estimated_memory_per_account
        total_cpu_needed = account_count * estimated_cpu_per_account
        
        memory_utilization = (total_memory_needed / (memory.total / (1024**2))) * 100
        cpu_utilization = min(total_cpu_needed, 100)
        
        embed.add_field(
            name="📊 Resource Estimates",
            value=f"• **Memory Usage:** {memory_utilization:.1f}% ({total_memory_needed}MB)\n" +
                  f"• **CPU Usage:** {cpu_utilization:.1f}%\n" +
                  f"• **Account Load:** {account_count} accounts",
            inline=True
        )
        
        # Performance assessment
        if memory_utilization > 85 or cpu_utilization > 85:
            performance = "🔴 System Overload Risk"
            recommendation = "Consider upgrading server specs"
        elif memory_utilization > 70 or cpu_utilization > 70:
            performance = "🟡 High Resource Usage"
            recommendation = "Monitor closely, plan scaling"
        else:
            performance = "🟢 Optimal Performance"
            recommendation = "System can handle this load"
        
        embed.add_field(
            name="⚡ Performance Assessment",
            value=f"**Status:** {performance}\n**Recommendation:** {recommendation}",
            inline=True
        )
        
        embed.add_field(
            name="🔗 Next Steps",
            value="• Use `!layered_system_stats` for real-time monitoring\n" +
                  "• Deploy copy trading service to test actual performance\n" +
                  "• Consider `!scaling_roadmap` for upgrade planning",
            inline=False
        )
        
        await ctx.send(embed=embed)
        
    except Exception as e:
        await ctx.send(f"❌ Error running performance test: {str(e)}")
        logger.error(f"Error in layered_performance_test: {e}")

@bot.command()
async def layered_system_stats(ctx):
    """Display current system statistics"""
    if not ctx.author.guild_permissions.administrator:
        await ctx.send("❌ Only administrators can view system stats.")
        return
    
    try:
        # Get system information
        memory = psutil.virtual_memory()
        cpu_percent = psutil.cpu_percent(interval=1)
        boot_time = datetime.fromtimestamp(psutil.boot_time())
        uptime = datetime.now() - boot_time
        
        embed = discord.Embed(
            title="📊 System Statistics",
            description="Current Discord UI Service performance metrics",
            color=0x3498db,
            timestamp=datetime.now()
        )
        
        # Memory stats
        embed.add_field(
            name="💾 Memory Usage",
            value=f"• **Used:** {memory.percent}%\n" +
                  f"• **Available:** {memory.available / (1024**3):.1f}GB\n" +
                  f"• **Total:** {memory.total / (1024**3):.1f}GB",
            inline=True
        )
        
        # CPU stats
        embed.add_field(
            name="🖥️ CPU Usage",
            value=f"• **Current:** {cpu_percent}%\n" +
                  f"• **Cores:** {psutil.cpu_count()}\n" +
                  f"• **Threads:** {psutil.cpu_count(logical=True)}",
            inline=True
        )
        
        # Service stats
        embed.add_field(
            name="🤖 Discord Service",
            value=f"• **Latency:** {round(bot.latency * 1000)}ms\n" +
                  f"• **Guilds:** {len(bot.guilds)}\n" +
                  f"• **Uptime:** {str(uptime).split('.')[0]}",
            inline=True
        )
        
        # VIP system status
        vip_status = "🟢 Online" if vip_settings["vip_tickets_enabled"] else "🔴 Offline"
        embed.add_field(
            name="⭐ VIP System",
            value=f"• **Status:** {vip_status}\n" +
                  f"• **Payment Options:** {sum([vip_settings['monthly_payment_enabled'], vip_settings['ib_linking_enabled']])}/2\n" +
                  f"• **Service:** UI Only",
            inline=True
        )
        
        embed.set_footer(text="Discord UI Service • Railway Deployment")
        await ctx.send(embed=embed)
        
    except Exception as e:
        await ctx.send(f"❌ Error getting system stats: {str(e)}")
        logger.error(f"Error in layered_system_stats: {e}")

@bot.command()
async def service_health(ctx):
    """Check health status of all microservices"""
    if not ctx.author.guild_permissions.administrator:
        await ctx.send("❌ Only administrators can check service health.")
        return
    
    try:
        health_data = await health_check(ServiceType.DISCORD_UI)
        
        embed = discord.Embed(
            title="🏥 Service Health Check",
            description="Microservices status overview",
            color=0x2ecc71,
            timestamp=datetime.now()
        )
        
        # Discord UI Service (current)
        embed.add_field(
            name="🎮 Discord UI Service",
            value=f"• **Status:** 🟢 Healthy\n" +
                  f"• **Memory:** {health_data['memory_usage']:.1f}%\n" +
                  f"• **CPU:** {health_data['cpu_usage']:.1f}%\n" +
                  f"• **Platform:** Railway",
            inline=True
        )
        
        # Discord Forwarder Service (placeholder)
        embed.add_field(
            name="📡 Discord Forwarder",
            value="• **Status:** 🟡 Not Deployed\n" +
                  "• **Platform:** Railway\n" +
                  "• **Function:** Telegram → Discord\n" +
                  "• **Cost:** FREE",
            inline=True
        )
        
        # Copy Trading Service (placeholder)
        embed.add_field(
            name="💹 Copy Trading Service",
            value="• **Status:** 🟡 Not Deployed\n" +
                  "• **Platform:** Windows VPS\n" +
                  "• **Function:** MT5 Integration\n" +
                  "• **Cost:** $48/month",
            inline=True
        )
        
        embed.add_field(
            name="📈 Deployment Progress",
            value="✅ Discord UI Service (Active)\n" +
                  "⏳ Discord Forwarder (Pending)\n" +
                  "⏳ Copy Trading Service (Pending)",
            inline=False
        )
        
        await ctx.send(embed=embed)
        
    except Exception as e:
        await ctx.send(f"❌ Error checking service health: {str(e)}")
        logger.error(f"Error in service_health: {e}")

# Health check endpoint for Railway
@bot.command()
async def ping(ctx):
    """Simple ping command for health checks"""
    latency = round(bot.latency * 1000)
    await ctx.send(f"🏓 Pong! Latency: {latency}ms")

if __name__ == "__main__":
    try:
        # Check for required environment variables
        if not config.discord_token:
            logger.error("DISCORD_TOKEN environment variable is required")
            exit(1)
        
        # Start the bot
        logger.info("Starting Discord UI Service...")
        bot.run(config.discord_token)
        
    except Exception as e:
        logger.error(f"Failed to start Discord UI Service: {e}")
        exit(1)
