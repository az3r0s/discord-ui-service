# Discord UI Service

**Purpose**: Handle all Discord commands, VIP management, user interactions, and administrative functions.

**Hosting**: Railway (FREE tier)

**Dependencies**: None (completely independent service)

## 🎯 **Service Responsibilities**

- ✅ Discord slash commands and prefix commands
- ✅ VIP ticket system and management  
- ✅ User interaction handling
- ✅ Administrative controls
- ✅ Server optimization commands
- ✅ Performance monitoring commands
- ❌ NO Telegram integration (handled by forwarder service)
- ❌ NO Copy trading logic (handled by copy trading service)

## 🚀 **Quick Deploy to Railway**

1. **Push to GitHub:**
   ```bash
   git init
   git add .
   git commit -m "Discord UI Service"
   git remote add origin https://github.com/yourusername/discord-ui-service.git
   git push -u origin main
   ```

2. **Deploy to Railway:**
   - Go to railway.app
   - Connect GitHub repository
   - Select this service directory
   - Add environment variables from `.env`
   - Deploy!

## 📋 **Environment Variables**

Copy from `../shared/.env.template` and set:

```env
DISCORD_TOKEN=your_discord_bot_token
DISCORD_GUILD_ID=your_guild_id
SIGNALS_CHANNEL_ID=your_signals_channel_id
VIP_ANALYSIS_CHANNEL_ID=your_vip_analysis_channel_id
ENABLE_VIP_TICKETS=true
ENABLE_MONTHLY_PAYMENT=true
ENABLE_IB_LINKING=true
LOG_LEVEL=INFO
```

## 🔧 **Local Development**

```bash
# Install dependencies
pip install -r requirements.txt

# Set environment variables
cp ../shared/.env.template .env
# Edit .env with your values

# Run the service
python main.py
```

## 📊 **Available Commands**

### VIP Management
- `!toggle_vip_tickets` - Enable/disable VIP upgrade tickets
- `!toggle_monthly_payment` - Toggle monthly payment option
- `!toggle_ib_linking` - Toggle IB account linking option  
- `!vip_maintenance_status` - View all VIP settings

### Server Management
- `!server_optimization_guide` - Get hosting recommendations
- `!check_server_readiness` - Validate system for production
- `!scaling_roadmap` - View scaling strategy

### Performance Testing
- `!layered_performance_test [accounts]` - Test system capacity
- `!layered_system_stats` - Real-time performance monitoring
- `!bulk_add_accounts [count]` - Add multiple test accounts
- `!optimize_system` - Auto-optimize system performance

## 🔗 **Service Integration**

This service is completely independent but can communicate with other services via:
- **Shared configuration** (environment variables)
- **Discord API** (bot interactions)
- **Health check endpoints** (optional)

## 🛡️ **Security Features**

- Administrator-only commands
- Permission validation
- Rate limiting on sensitive operations
- Secure environment variable handling

## 📈 **Scaling**

Railway free tier provides:
- 512MB RAM
- 0.5 vCPU shared  
- $5/month credit
- Auto-sleep after inactivity

Perfect for Discord command handling! Upgrade to paid tier ($5/month) if you need always-on availability.
