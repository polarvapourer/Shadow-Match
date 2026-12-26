// @Author: Ibrahim Bashir
// @Date: 26 December 2026
// @Version: 1.0.0

package shadowmatch;

import com.google.gson.Gson;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import java.io.IOException;
import java.io.InputStreamReader;
import java.io.PrintStream;
import java.io.Reader;
import java.nio.charset.StandardCharsets;

/** Reads {"request":..., "reply":...} from input and prints each step's result. */
public final class Main {
    private Main() {
    }

    public static void main(String[] args) throws IOException {
        // UTF-8 is named on purpose, so Windows cannot pick another encoding.
        try (Reader in = new InputStreamReader(System.in, StandardCharsets.UTF_8)) {
            JsonObject input = JsonParser.parseReader(in).getAsJsonObject();
            PrintStream out = new PrintStream(System.out, true, StandardCharsets.UTF_8);
            out.print(new Gson().toJson(Pipeline.run(input.get("request"), input.getAsJsonObject("reply"))));
        }
    }
}