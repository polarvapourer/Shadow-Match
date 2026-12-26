// @Author: Ibrahim Bashir
// @Date: 26 December 2026
// @Version: 1.0.0

package shadowmatch;

import static org.junit.jupiter.api.Assertions.assertEquals;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import org.junit.jupiter.api.Test;

class PipelineTest {
    /** Turns JSON text into an object, so tests are short to write. */
    private static JsonObject json(String text) {
        return JsonParser.parseString(text).getAsJsonObject();
    }

    @Test
    void promptKeepsNewlines() {
        JsonObject full = Pipeline.applyDefaults(json(
                "{\"model\":\"demo\",\"messages\":[{\"role\":\"user\",\"content\":\"one\\ntwo\"}]}"));
        assertEquals("User: one\ntwo\nAssistant:", Pipeline.buildPrompt(full));
    }

    @Test
    void responseHasBothUsageCounts() {
        JsonObject full = Pipeline.applyDefaults(json(
                "{\"model\":\"demo\",\"messages\":[{\"role\":\"user\",\"content\":\"hi\"}]}"));
        JsonObject reply = json(
                "{\"text\":\"Hi\",\"input_tokens\":3,\"output_tokens\":2,\"done_reason\":\"stop\"}");
        assertEquals("{\"input_tokens\":3,\"output_tokens\":2}",
                Pipeline.buildResponse(full, reply).getAsJsonObject("usage").toString());
    }

    @Test
    void symbolsAreWrittenAsTheyAre() {
        JsonObject request = json(
                "{\"model\":\"demo\",\"messages\":[{\"role\":\"user\",\"content\":\"1 < 2\"}]}");
        JsonObject reply = json(
                "{\"text\":\"Hi\",\"input_tokens\":3,\"output_tokens\":2,\"done_reason\":\"stop\"}");
        String defaults = Pipeline.run(request, reply).get("defaults");
        assertEquals(true, defaults.contains("1 < 2"));
    }

    @Test
    void sizeLimitIs4000Bytes() {
        String start = "{\"model\":\"demo\",\"messages\":[{\"role\":\"user\",\"content\":\"";
        String end = "\"}]}";
        assertEquals("ok", Pipeline.validate(json(start + "x".repeat(4000) + end)));
        assertEquals("prompt is too large", Pipeline.validate(json(start + "x".repeat(4001) + end)));
    }
}
