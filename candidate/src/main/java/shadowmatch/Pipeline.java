// @Author: Ibrahim Bashir
// @Date: 26 December 2026
// @Version: 1.0.0

package shadowmatch;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import java.math.BigDecimal;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** The new version of the pipeline. It should behave like the Python one. */
public final class Pipeline {
    static final int MAX_PROMPT_BYTES = 4000;
    static final int MAX_TOKENS_LIMIT = 1024;

    // serializeNulls keeps "null" values, as Python does.
    private static final Gson GSON = new GsonBuilder().serializeNulls().disableHtmlEscaping().create();

    private Pipeline() {
    }

    /** Run every step and return each step's result as text. */
    public static Map<String, String> run(JsonElement request, JsonObject reply) {
        Map<String, String> stages = new LinkedHashMap<>();
        stages.put("validate", validate(request));
        if (!stages.get("validate").equals("ok")) {
            return stages;
        }
        JsonObject full = applyDefaults(request.getAsJsonObject());
        stages.put("defaults", GSON.toJson(full));
        stages.put("prompt", buildPrompt(full));
        stages.put("response", GSON.toJson(buildResponse(full, reply)));
        return stages;
    }

    /** True if the value is JSON text (not a number, list or null). */
    private static boolean isText(JsonElement value) {
        return value != null && value.isJsonPrimitive() && value.getAsJsonPrimitive().isString();
    }

    private static boolean isFilledText(JsonElement value) {
        return isText(value) && !value.getAsString().isEmpty();
    }

    private static boolean isNumber(JsonElement value) {
        return value.isJsonPrimitive() && value.getAsJsonPrimitive().isNumber();
    }

    private static int bytes(JsonElement text) {
        return text.getAsString().getBytes(StandardCharsets.UTF_8).length;
    }

    static String validate(JsonElement element) {
        if (element == null || !element.isJsonObject()) {
            return "request must be an object";
        }
        JsonObject request = element.getAsJsonObject();

        if (!isFilledText(request.get("model"))) {
            return "model is required";
        }
        if (request.has("system") && !isText(request.get("system"))) {
            return "system must be text";
        }

        JsonElement messages = request.get("messages");
        if (messages == null || !messages.isJsonArray() || messages.getAsJsonArray().isEmpty()) {
            return "messages must be a non-empty list";
        }
        int size = request.has("system") ? bytes(request.get("system")) : 0;
        for (JsonElement item : messages.getAsJsonArray()) {
            JsonElement role = item.isJsonObject() ? item.getAsJsonObject().get("role") : null;
            if (!isText(role) || !(role.getAsString().equals("user") || role.getAsString().equals("assistant"))) {
                return "each message needs role user or assistant";
            }
            JsonElement content = item.getAsJsonObject().get("content");
            if (!isFilledText(content)) {
                return "each message needs text content";
            }
            size += bytes(content);
        }

        if (request.has("max_tokens")) {
            JsonElement value = request.get("max_tokens");
            // Only digits: 10.5 and 1e2 are not whole numbers here.
            if (!isNumber(value) || !value.getAsString().matches("-?\\d+")
                    || !inRange(value, 1, MAX_TOKENS_LIMIT)) {
                return "max_tokens must be a whole number from 1 to 1024";
            }
        }
        if (request.has("temperature")) {
            JsonElement value = request.get("temperature");
            if (!isNumber(value) || !inRange(value, 0, 1)) {
                return "temperature must be a number from 0 to 1";
            }
        }
        if (request.has("stop")) {
            JsonElement stop = request.get("stop");
            if (!stop.isJsonArray() || stop.getAsJsonArray().size() > 4
                    || !stop.getAsJsonArray().asList().stream().allMatch(Pipeline::isFilledText)) {
                return "stop must be a list of up to 4 non-empty texts";
            }
        }

        // Size is counted in bytes, so both languages count the same way.
        if (size > MAX_PROMPT_BYTES) {
            return "prompt is too large";
        }
        return "ok";
    }

    private static boolean inRange(JsonElement value, int low, int high) {
        BigDecimal number = value.getAsBigDecimal();
        return number.compareTo(BigDecimal.valueOf(low)) >= 0
                && number.compareTo(BigDecimal.valueOf(high)) <= 0;
    }

    /** Fill in anything the caller left out. The order matches Python. */
    static JsonObject applyDefaults(JsonObject request) {
        JsonObject full = new JsonObject();
        full.add("model", request.get("model"));
        full.add("messages", request.get("messages"));
        full.addProperty("system", request.has("system") ? request.get("system").getAsString() : "");
        full.addProperty("max_tokens", request.has("max_tokens") ? request.get("max_tokens").getAsInt() : 256);
        full.addProperty("temperature",
                request.has("temperature") ? request.get("temperature").getAsDouble() : 0.7);
        full.add("stop", request.has("stop") ? request.get("stop") : new JsonArray());
        return full;
    }

    /** Join everything into the single text the model reads. */
    static String buildPrompt(JsonObject full) {
        List<String> lines = new ArrayList<>();
        String system = full.get("system").getAsString();
        if (!system.isEmpty()) {
            lines.add("System: " + system);
        }
        for (JsonElement item : full.getAsJsonArray("messages")) {
            JsonObject message = item.getAsJsonObject();
            String label = message.get("role").getAsString().equals("user") ? "User" : "Assistant";
            lines.add(label + ": " + message.get("content").getAsString());
        }
        lines.add("Assistant:");
        return String.join("\n", lines);
    }

    /** Turn the model's reply into our response. */
    static JsonObject buildResponse(JsonObject full, JsonObject reply) {
        String text = reply.get("text").getAsString();
        String stopReason = reply.get("done_reason").getAsString().equals("length") ? "max_tokens" : "end_turn";

        // Cut the text at the earliest stop sequence, if there is one.
        int cut = -1;
        for (JsonElement stop : full.getAsJsonArray("stop")) {
            int found = text.indexOf(stop.getAsString());
            if (found >= 0 && (cut < 0 || found < cut)) {
                cut = found;
            }
        }
        if (cut >= 0) {
            text = text.substring(0, cut);
            stopReason = "stop_sequence";
        }

        JsonObject block = new JsonObject();
        block.addProperty("type", "text");
        block.addProperty("text", text);
        JsonArray content = new JsonArray();
        content.add(block);

        JsonObject usage = new JsonObject();
        usage.addProperty("input_tokens", reply.get("input_tokens").getAsInt());
        usage.addProperty("output_tokens", reply.get("output_tokens").getAsInt());

        JsonObject response = new JsonObject();
        response.add("model", full.get("model"));
        response.add("content", content);
        response.add("usage", usage);
        response.addProperty("stop_reason", stopReason);
        return response;
    }
}
