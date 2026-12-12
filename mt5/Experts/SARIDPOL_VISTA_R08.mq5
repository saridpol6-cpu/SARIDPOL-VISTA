//+------------------------------------------------------------------+
//|                                            SARIDPOL_VISTA_R08.mq5 |
//|     SARIDPOL VISTA — First Executable MT5 Integration Prototype  |
//|        Copyright (c) 2026 SARIDPOL VISTA Project Owner           |
//+------------------------------------------------------------------+
//| HONEST PROTOTYPE BOUNDARY (R08):                                 |
//| - Implemented here: terminal/account/symbol checks, canonical    |
//|   symbol alias resolution (e.g. BTCUSD -> BTCUSDm), closed M5    |
//|   bar gating, spread/freshness/volume/stop-level validation,     |
//|   chart status panel, and safe SIGNAL_ONLY / DRY_RUN defaults.   |
//| - NOT yet connected to this EA: Python Engines 01-08, SQLite     |
//|   persistence, portfolio risk reservation, or live execution.    |
//| - Safety: NO Martingale, NO Grid, NO DLL, NO WebRequest,         |
//|   NO hidden retry loop, NO real/demo orders sent by default.     |
//+------------------------------------------------------------------+
#property copyright   "Copyright (c) 2026 SARIDPOL VISTA Project Owner"
#property version     "0.800"
#property strict
#property description "SARIDPOL VISTA R08 first MT5 prototype (SIGNAL_ONLY default)."

enum ENUM_VISTA_EXEC_MODE
{
   VISTA_MODE_SIGNAL_ONLY = 0, // Display & log signal state only (default, safe)
   VISTA_MODE_DRY_RUN     = 1  // Validate full pre-trade checks; never sends orders
};

//--- Inputs (all defaults strictly non-executing)
input string               InpCanonicalSymbol  = "BTCUSD";                // Canonical symbol name
input string               InpKnownAliases     = "BTCUSDm,BTCUSD.m,BTCUSD.r"; // Comma-separated aliases
input ENUM_TIMEFRAMES      InpSignalTimeframe  = PERIOD_M5;               // Closed-bar evaluation TF
input ENUM_VISTA_EXEC_MODE InpExecutionMode    = VISTA_MODE_SIGNAL_ONLY;  // Execution mode (safe default)
input bool                 InpEnableExecution  = false;                   // Master switch (MUST stay false in R08)
input int                  InpMaxSpreadPoints  = 100;                     // Max allowed spread in points
input int                  InpMaxQuoteAgeSec   = 30;                      // Max tick age in seconds (freshness)
input double               InpLotSize          = 0.01;                    // Reference lot size for constraint check
input int                  InpEmaFast          = 20;                      // Prototype fast EMA (closed bar)
input int                  InpEmaSlow          = 50;                      // Prototype slow EMA (closed bar)
input bool                 InpShowChartStatus  = true;                    // Show concise status via Comment()

//--- Runtime state (bounded, zero unbounded allocations)
string   g_resolved_symbol  = "";
datetime g_last_closed_bar  = 0;
string   g_ea_state         = "IDLE";
string   g_signal_state     = "WAIT";
string   g_last_reason      = "initializing";
int      g_handle_ema_fast  = INVALID_HANDLE;
int      g_handle_ema_slow  = INVALID_HANDLE;

//+------------------------------------------------------------------+
//| Helper: timestamped log message (never logs secrets/account IDs) |
//+------------------------------------------------------------------+
void VistaLog(const string level, const string msg)
{
   PrintFormat("[%s] [VISTA_R08] [%s] %s",
               TimeToString(TimeGMT(), TIME_DATE | TIME_SECONDS),
               level,
               msg);
}

//+------------------------------------------------------------------+
//| Helper: trim whitespace from alias token                         |
//+------------------------------------------------------------------+
string TrimSpaces(string value)
{
   StringTrimLeft(value);
   StringTrimRight(value);
   return value;
}

//+------------------------------------------------------------------+
//| Helper: resolve canonical symbol (e.g. BTCUSD -> BTCUSDm)        |
//+------------------------------------------------------------------+
bool ResolveBrokerSymbol(string &out_symbol)
{
   // 1. Exact canonical match on chart or broker symbols
   if(SymbolSelect(InpCanonicalSymbol, true))
   {
      out_symbol = InpCanonicalSymbol;
      return true;
   }

   // 2. Configured explicit alias list
   string aliases[];
   int count = StringSplit(InpKnownAliases, ',', aliases);
   for(int i = 0; i < count; i++)
   {
      string candidate = TrimSpaces(aliases[i]);
      if(candidate == "")
         continue;
      if(SymbolSelect(candidate, true))
      {
         out_symbol = candidate;
         return true;
      }
   }

   // 3. Scan available broker symbols for case-insensitive prefix match
   int total = SymbolsTotal(false);
   string canon_upper = InpCanonicalSymbol;
   StringToUpper(canon_upper);
   for(int i = 0; i < total; i++)
   {
      string sym = SymbolName(i, false);
      string sym_upper = sym;
      StringToUpper(sym_upper);
      if(StringFind(sym_upper, canon_upper, 0) == 0)
      {
         if(SymbolSelect(sym, true))
         {
            out_symbol = sym;
            return true;
         }
      }
   }
   return false;
}

//+------------------------------------------------------------------+
//| Helper: validate symbol/volume/spread/freshness/account gates    |
//+------------------------------------------------------------------+
bool ValidateMarketConditions(string &out_reason, long &out_spread_pts)
{
   out_spread_pts = 0;

   if(!TerminalInfoInteger(TERMINAL_CONNECTED))
   {
      out_reason = "BLOCKED: terminal disconnected";
      return false;
   }

   ENUM_ACCOUNT_TRADE_MODE acct_mode =
      (ENUM_ACCOUNT_TRADE_MODE)AccountInfoInteger(ACCOUNT_TRADE_MODE);
   if(acct_mode == ACCOUNT_TRADE_MODE_REAL)
   {
      out_reason = "BLOCKED: real account rejected by R08 prototype";
      return false;
   }

   if(g_resolved_symbol == "")
   {
      out_reason = "BLOCKED: symbol unresolved";
      return false;
   }

   long trade_mode = SymbolInfoInteger(g_resolved_symbol, SYMBOL_TRADE_MODE);
   if(trade_mode == SYMBOL_TRADE_MODE_DISABLED || trade_mode == SYMBOL_TRADE_MODE_CLOSEONLY)
   {
      out_reason = "BLOCKED: symbol trading disabled/close-only";
      return false;
   }

   MqlTick tick;
   if(!SymbolInfoTick(g_resolved_symbol, tick))
   {
      out_reason = "BLOCKED: no market tick available";
      return false;
   }

   if(tick.time <= 0 || tick.bid <= 0.0 || tick.ask <= 0.0 || tick.ask < tick.bid)
   {
      out_reason = "BLOCKED: invalid quote bid/ask";
      return false;
   }

   datetime now_srv = TimeCurrent();
   if(now_srv > 0 && (now_srv - tick.time) > InpMaxQuoteAgeSec)
   {
      out_reason = StringFormat("BLOCKED: stale quote (%d sec)", (int)(now_srv - tick.time));
      return false;
   }

   out_spread_pts = SymbolInfoInteger(g_resolved_symbol, SYMBOL_SPREAD);
   if(out_spread_pts < 0 || out_spread_pts > InpMaxSpreadPoints)
   {
      out_reason = StringFormat("BLOCKED: spread %d > max %d pts", (int)out_spread_pts, InpMaxSpreadPoints);
      return false;
   }

   double vol_min  = SymbolInfoDouble(g_resolved_symbol, SYMBOL_VOLUME_MIN);
   double vol_max  = SymbolInfoDouble(g_resolved_symbol, SYMBOL_VOLUME_MAX);
   double vol_step = SymbolInfoDouble(g_resolved_symbol, SYMBOL_VOLUME_STEP);
   if(vol_min <= 0.0 || vol_max < vol_min || vol_step <= 0.0)
   {
      out_reason = "BLOCKED: invalid broker volume spec";
      return false;
   }
   if(InpLotSize < vol_min || InpLotSize > vol_max)
   {
      out_reason = StringFormat("BLOCKED: lot %.4f outside [%.4f, %.4f]", InpLotSize, vol_min, vol_max);
      return false;
   }

   double stops_level  = (double)SymbolInfoInteger(g_resolved_symbol, SYMBOL_TRADE_STOPS_LEVEL);
   double freeze_level = (double)SymbolInfoInteger(g_resolved_symbol, SYMBOL_TRADE_FREEZE_LEVEL);
   if(stops_level < 0.0 || freeze_level < 0.0)
   {
      out_reason = "BLOCKED: invalid stops/freeze level";
      return false;
   }

   out_reason = "OK: pre-trade checks passed (no execution in R08)";
   return true;
}

//+------------------------------------------------------------------+
//| Render concise chart status panel                                |
//+------------------------------------------------------------------+
void UpdateChartStatus(const long spread_pts)
{
   if(!InpShowChartStatus)
      return;

   string mode_str = (InpExecutionMode == VISTA_MODE_DRY_RUN) ? "DRY_RUN" : "SIGNAL_ONLY";
   string txt = StringFormat(
      "SARIDPOL VISTA R08 Prototype (Non-Executing)\n"
      "State: %s | Mode: %s | MasterExec: %s\n"
      "Symbol: %s (canon: %s) | TF: %s\n"
      "Last Closed Bar: %s\n"
      "Spread: %d pts | Signal: %s\n"
      "Reason: %s\n"
      "Boundary: Core E01-E08/SQLite NOT connected yet.",
      g_ea_state,
      mode_str,
      InpEnableExecution ? "TRUE (BLOCKED IN R08)" : "FALSE",
      (g_resolved_symbol == "" ? "<unresolved>" : g_resolved_symbol),
      InpCanonicalSymbol,
      EnumToString(InpSignalTimeframe),
      (g_last_closed_bar > 0 ? TimeToString(g_last_closed_bar, TIME_DATE | TIME_MINUTES) : "none"),
      (int)spread_pts,
      g_signal_state,
      g_last_reason
   );
   Comment(txt);
}

//+------------------------------------------------------------------+
//| Release indicator handles safely                                 |
//+------------------------------------------------------------------+
void ReleaseHandles()
{
   if(g_handle_ema_fast != INVALID_HANDLE)
   {
      IndicatorRelease(g_handle_ema_fast);
      g_handle_ema_fast = INVALID_HANDLE;
   }
   if(g_handle_ema_slow != INVALID_HANDLE)
   {
      IndicatorRelease(g_handle_ema_slow);
      g_handle_ema_slow = INVALID_HANDLE;
   }
}

//+------------------------------------------------------------------+
//| Expert initialization                                            |
//+------------------------------------------------------------------+
int OnInit()
{
   g_ea_state        = "IDLE";
   g_signal_state    = "WAIT";
   g_last_closed_bar = 0;

   if(InpEmaFast < 2 || InpEmaSlow <= InpEmaFast || InpMaxSpreadPoints < 0 || InpMaxQuoteAgeSec < 1)
   {
      g_last_reason = "INVALID INPUTS: check EMA/spread/quote-age parameters";
      VistaLog("ERROR", g_last_reason);
      return INIT_PARAMETERS_INCORRECT;
   }

   // Hard R08 safeguard: master execution switch cannot execute orders in R08
   if(InpEnableExecution)
   {
      VistaLog("WARN", "InpEnableExecution=true requested, but R08 prototype NEVER executes orders.");
   }

   if(!ResolveBrokerSymbol(g_resolved_symbol))
   {
      g_last_reason = StringFormat("BLOCKED: could not resolve alias for '%s'", InpCanonicalSymbol);
      VistaLog("ERROR", g_last_reason);
      UpdateChartStatus(0);
      return INIT_SUCCEEDED; // Stay safely IDLE until symbol appears
   }

   int digits      = (int)SymbolInfoInteger(g_resolved_symbol, SYMBOL_DIGITS);
   double point    = SymbolInfoDouble(g_resolved_symbol, SYMBOL_POINT);
   double tick_sz  = SymbolInfoDouble(g_resolved_symbol, SYMBOL_TRADE_TICK_SIZE);
   double tick_val = SymbolInfoDouble(g_resolved_symbol, SYMBOL_TRADE_TICK_VALUE);
   double vol_min  = SymbolInfoDouble(g_resolved_symbol, SYMBOL_VOLUME_MIN);
   double vol_max  = SymbolInfoDouble(g_resolved_symbol, SYMBOL_VOLUME_MAX);
   double vol_step = SymbolInfoDouble(g_resolved_symbol, SYMBOL_VOLUME_STEP);

   VistaLog("INFO", StringFormat(
      "Initialized symbol=%s digits=%d point=%.8f tick_size=%.8f tick_value=%.4f vol=[%.4f,%.4f,step=%.4f]",
      g_resolved_symbol, digits, point, tick_sz, tick_val, vol_min, vol_max, vol_step
   ));

   g_handle_ema_fast = iMA(g_resolved_symbol, InpSignalTimeframe, InpEmaFast, 0, MODE_EMA, PRICE_CLOSE);
   g_handle_ema_slow = iMA(g_resolved_symbol, InpSignalTimeframe, InpEmaSlow, 0, MODE_EMA, PRICE_CLOSE);
   if(g_handle_ema_fast == INVALID_HANDLE || g_handle_ema_slow == INVALID_HANDLE)
   {
      g_last_reason = "ERROR: failed to create EMA handles";
      VistaLog("ERROR", g_last_reason);
      ReleaseHandles();
      return INIT_FAILED;
   }

   g_ea_state    = "READY_NON_EXECUTING";
   g_last_reason = "initialized safely in non-executing mode";
   UpdateChartStatus(SymbolInfoInteger(g_resolved_symbol, SYMBOL_SPREAD));
   return INIT_SUCCEEDED;
}

//+------------------------------------------------------------------+
//| Expert deinitialization                                          |
//+------------------------------------------------------------------+
void OnDeinit(const int reason)
{
   ReleaseHandles();
   if(InpShowChartStatus)
      Comment("");
   VistaLog("INFO", StringFormat("Deinitialized (reason=%d)", reason));
}

//+------------------------------------------------------------------+
//| Expert tick handler — closed-bar gated, bounded, non-executing   |
//+------------------------------------------------------------------+
void OnTick()
{
   if(g_resolved_symbol == "")
   {
      if(!ResolveBrokerSymbol(g_resolved_symbol))
      {
         g_ea_state     = "IDLE";
         g_signal_state = "WAIT";
         g_last_reason  = "BLOCKED: symbol unresolved";
         UpdateChartStatus(0);
         return;
      }
      if(g_handle_ema_fast == INVALID_HANDLE || g_handle_ema_slow == INVALID_HANDLE)
      {
         g_handle_ema_fast = iMA(g_resolved_symbol, InpSignalTimeframe, InpEmaFast, 0, MODE_EMA, PRICE_CLOSE);
         g_handle_ema_slow = iMA(g_resolved_symbol, InpSignalTimeframe, InpEmaSlow, 0, MODE_EMA, PRICE_CLOSE);
      }
   }

   // Closed-bar gate (shift = 1): never confirm a signal on forming bar (shift = 0)
   datetime closed_bar_time = iTime(g_resolved_symbol, InpSignalTimeframe, 1);
   if(closed_bar_time <= 0)
   {
      g_ea_state     = "IDLE";
      g_signal_state = "WAIT";
      g_last_reason  = "WAIT: closed bar history unavailable";
      UpdateChartStatus(0);
      return;
   }

   // Only recompute when a new bar has closed (low CPU/RAM footprint for 1 GB VPS)
   if(closed_bar_time == g_last_closed_bar)
      return;
   g_last_closed_bar = closed_bar_time;

   long spread_pts = 0;
   string reason   = "";
   bool ok = ValidateMarketConditions(reason, spread_pts);
   g_last_reason = reason;
   if(!ok)
   {
      g_ea_state     = "BLOCKED";
      g_signal_state = "WAIT";
      VistaLog("WARN", reason);
      UpdateChartStatus(spread_pts);
      return;
   }

   // Read indicator values on closed bar ONLY (shift = 1)
   double ema_fast_buf[1];
   double ema_slow_buf[1];
   if(CopyBuffer(g_handle_ema_fast, 0, 1, 1, ema_fast_buf) != 1 ||
      CopyBuffer(g_handle_ema_slow, 0, 1, 1, ema_slow_buf) != 1)
   {
      g_ea_state     = "READY_NON_EXECUTING";
      g_signal_state = "WAIT";
      g_last_reason  = "WAIT: indicator buffers not ready";
      UpdateChartStatus(spread_pts);
      return;
   }

   double close_prev = iClose(g_resolved_symbol, InpSignalTimeframe, 1);
   if(ema_fast_buf[0] > ema_slow_buf[0] && close_prev > ema_fast_buf[0])
      g_signal_state = "BULL_CONTEXT_ONLY";
   else if(ema_fast_buf[0] < ema_slow_buf[0] && close_prev < ema_fast_buf[0])
      g_signal_state = "BEAR_CONTEXT_ONLY";
   else
      g_signal_state = "WAIT";

   g_ea_state = "READY_NON_EXECUTING";

   // CRITICAL R08 SAFETY: OrderSend / CTrade intentionally NOT called in this prototype.
   // Even if InpEnableExecution is toggled true, R08 emits logs/status only.
   VistaLog("INFO", StringFormat(
      "ClosedBar=%s symbol=%s signal=%s ema_fast=%.2f ema_slow=%.2f spread=%d pts | %s",
      TimeToString(closed_bar_time, TIME_DATE | TIME_MINUTES),
      g_resolved_symbol,
      g_signal_state,
      ema_fast_buf[0],
      ema_slow_buf[0],
      (int)spread_pts,
      g_last_reason
   ));
   UpdateChartStatus(spread_pts);
}
//+------------------------------------------------------------------+
