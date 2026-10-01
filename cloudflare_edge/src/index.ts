/**
 * Cloudflare Edge Worker - 24/7 Webhook & R2 Storage Gateway
 * Ecossistema Multi-Agente de Social Commerce
 */

export interface Env {
  MEDIA_BUCKET: R2Bucket;
  TELEGRAM_BOT_NAME?: string;
  TELEGRAM_BOT_TOKEN?: string;
  SUPABASE_URL?: string;
  SUPABASE_SERVICE_ROLE_KEY?: string;
  ENVIRONMENT?: string;
}

interface TelegramCallbackQuery {
  id: string;
  from: {
    id: number;
    first_name: string;
    username?: string;
  };
  message?: {
    message_id: number;
    chat: {
      id: number;
    };
    text?: string;
  };
  data?: string;
}

interface TelegramUpdate {
  update_id: number;
  message?: {
    message_id: number;
    chat: {
      id: number;
    };
    text?: string;
    from?: {
      id: number;
      username?: string;
    };
  };
  callback_query?: TelegramCallbackQuery;
}

export default {
  /**
   * HTTP Request Handler: Webhooks, Healthchecks e Gateway de Mídia
   */
  async fetch(request: Request, env: Env, ctx: ExecutionContext): Promise<Response> {
    const url = new URL(request.url);

    // 1. Health Check
    if (url.pathname === "/" || url.pathname === "/health") {
      return new Response(
        JSON.stringify({
          status: "healthy",
          service: "social-commerce-edge-worker",
          environment: env.ENVIRONMENT || "production",
          timestamp: new Date().toISOString(),
          r2_binding_active: !!env.MEDIA_BUCKET,
        }),
        {
          headers: { "Content-Type": "application/json" },
          status: 200,
        }
      );
    }

    // 2. Telegram Webhook Endpoint
    if (url.pathname === "/webhook/telegram" && request.method === "POST") {
      try {
        const update: TelegramUpdate = await request.json();
        return await handleTelegramUpdate(update, env, ctx);
      } catch (err: any) {
        return new Response(
          JSON.stringify({ error: "Failed to process update", details: err.message }),
          { status: 400, headers: { "Content-Type": "application/json" } }
        );
      }
    }

    // 3. R2 Media Delivery Gateway
    if (url.pathname.startsWith("/media/") && request.method === "GET") {
      const key = url.pathname.replace("/media/", "");
      if (!key) {
        return new Response("Media key required", { status: 400 });
      }

      if (!env.MEDIA_BUCKET) {
        return new Response("R2 Media Bucket binding not configured", { status: 500 });
      }

      const object = await env.MEDIA_BUCKET.get(key);
      if (!object) {
        return new Response("Media not found", { status: 404 });
      }

      const headers = new Headers();
      object.writeHttpMetadata(headers);
      headers.set("etag", object.httpEtag);
      headers.set("Cache-Control", "public, max-age=31536000, immutable");

      return new Response(object.body, { headers });
    }

    return new Response("Not Found", { status: 404 });
  },

  /**
   * Cron Trigger Handler (Executado a cada 2 horas)
   */
  async scheduled(controller: ScheduledController, env: Env, ctx: ExecutionContext): Promise<void> {
    console.log(`[Cron Trigger] Executado em: ${new Date(controller.scheduledTime).toISOString()}`);
    // Rotina periódica: acionar verificação de tendências e status de afiliados
  },
};

/**
 * Processador de Updates do Telegram (Human-in-the-Loop Instantâneo)
 */
async function handleTelegramUpdate(
  update: TelegramUpdate,
  env: Env,
  ctx: ExecutionContext
): Promise<Response> {
  // Processamento de cliques em botões Inline (Aprovar / Rejeitar)
  if (update.callback_query) {
    const callback = update.callback_query;
    const data = callback.data || "";
    const [action, approvalId] = data.split(":");

    let responseText = "Decisão registrada!";
    let statusUpdate = "RESOLVED";

    if (action === "approve_sample") {
      statusUpdate = "APPROVED";
      responseText = "✅ Amostra física aprovada com sucesso! O envio foi liberado.";
    } else if (action === "reject_sample") {
      statusUpdate = "REJECTED";
      responseText = "❌ Amostra rejeitada. Operação cancelada.";
    } else if (action === "approve_price") {
      statusUpdate = "APPROVED";
      responseText = "✅ Preço de venda e margens aprovados!";
    } else if (action === "reject_price") {
      statusUpdate = "REJECTED";
      responseText = "❌ Preço rejeitado para revisão.";
    }

    // Se Supabase estiver configurado, sincronizar estado na tabela pending_approvals
    if (env.SUPABASE_URL && env.SUPABASE_SERVICE_ROLE_KEY && approvalId) {
      ctx.waitUntil(
        updateDatabaseApproval(env, approvalId, statusUpdate)
      );
    }

    // Responder ao callback query do Telegram instantaneamente (< 100ms)
    if (env.TELEGRAM_BOT_TOKEN && callback.id) {
      ctx.waitUntil(
        sendTelegramAnswer(env.TELEGRAM_BOT_TOKEN, callback.id, responseText)
      );
    }

    return new Response(
      JSON.stringify({
        success: true,
        action,
        approval_id: approvalId,
        status: statusUpdate,
      }),
      { status: 200, headers: { "Content-Type": "application/json" } }
    );
  }

  // Processamento de mensagens de texto e comandos básicos
  if (update.message && update.message.text) {
    const text = update.message.text;
    const chatId = update.message.chat.id;

    if (text.startsWith("/status") || text.startsWith("/start")) {
      const reply = `🤖 **Social Commerce Edge Bot**\n\nStatus: Online 🟢\nBorda: Cloudflare Workers (24/7)\nStorage: R2 Media Active\n\nAguardando aprovações automáticas de campanhas e amostras.`;
      
      if (env.TELEGRAM_BOT_TOKEN) {
        ctx.waitUntil(
          sendTelegramMessage(env.TELEGRAM_BOT_TOKEN, chatId, reply)
        );
      }
    }
  }

  return new Response(JSON.stringify({ ok: true }), {
    status: 200,
    headers: { "Content-Type": "application/json" },
  });
}

/**
 * Atualiza o status da aprovação no Supabase via REST API
 */
async function updateDatabaseApproval(env: Env, approvalId: string, status: string): Promise<void> {
  try {
    const endpoint = `${env.SUPABASE_URL}/rest/v1/pending_approvals?id=eq.${approvalId}`;
    await fetch(endpoint, {
      method: "PATCH",
      headers: {
        "apikey": env.SUPABASE_SERVICE_ROLE_KEY || "",
        "Authorization": `Bearer ${env.SUPABASE_SERVICE_ROLE_KEY}`,
        "Content-Type": "application/json",
        "Prefer": "return=representation",
      },
      body: JSON.stringify({
        status: status,
        resolved_at: new Date().toISOString(),
      }),
    });
  } catch (error) {
    console.error("[Edge Worker] Erro ao sincronizar com Supabase:", error);
  }
}

/**
 * Envia notificação de resposta ao clique de botão no Telegram
 */
async function sendTelegramAnswer(botToken: string, callbackQueryId: string, text: string): Promise<void> {
  try {
    const url = `https://api.telegram.org/bot${botToken}/answerCallbackQuery`;
    await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        callback_query_id: callbackQueryId,
        text: text,
        show_alert: true,
      }),
    });
  } catch (error) {
    console.error("[Edge Worker] Erro ao responder Telegram callback:", error);
  }
}

/**
 * Envia mensagem direta para um chat no Telegram
 */
async function sendTelegramMessage(botToken: string, chatId: number, text: string): Promise<void> {
  try {
    const url = `https://api.telegram.org/bot${botToken}/sendMessage`;
    await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        chat_id: chatId,
        text: text,
        parse_mode: "Markdown",
      }),
    });
  } catch (error) {
    console.error("[Edge Worker] Erro ao enviar mensagem Telegram:", error);
  }
}
