// ~/kafka-groups/Watcher.java: a group member that says which partitions it owns, and how much it reads each second
// ./run Watcher.java <group> <name> [config=value ...]
import java.time.Duration;
import java.time.LocalTime;
import java.time.format.DateTimeFormatter;
import java.util.*;
import org.apache.kafka.clients.consumer.*;
import org.apache.kafka.common.TopicPartition;
import org.apache.kafka.common.errors.WakeupException;

public class Watcher {
    static final DateTimeFormatter TIME = DateTimeFormatter.ofPattern("HH:mm:ss.SSS");

    static void say(String name, String what) {
        System.out.println(LocalTime.now().format(TIME) + " " + name + " " + what);
    }

    static List<Integer> numbers(Collection<TopicPartition> parts) {     // [orders-4, orders-1] -> [1, 4]
        return parts.stream().map(TopicPartition::partition).sorted().toList();
    }

    public static void main(String[] args) {
        String group = args[0], name = args[1];
        Properties props = new Properties();
        props.put("bootstrap.servers", "kcg-1:9092,kcg-2:9092,kcg-3:9092");
        props.put("group.id", group);
        props.put("client.id", name);
        props.put("key.deserializer", "org.apache.kafka.common.serialization.StringDeserializer");
        props.put("value.deserializer", "org.apache.kafka.common.serialization.StringDeserializer");
        for (String arg : Arrays.copyOfRange(args, 2, args.length)) {      // extra settings: name=value
            String[] kv = arg.split("=", 2);
            props.put(kv[0], kv[1]);
        }

        KafkaConsumer<String, String> consumer = new KafkaConsumer<>(props);
        Set<TopicPartition> mine = new HashSet<>();
        consumer.subscribe(List.of("orders"), new ConsumerRebalanceListener() {
            public void onPartitionsRevoked(Collection<TopicPartition> parts) {
                mine.removeAll(parts);
                say(name, "revoked  " + numbers(parts) + "  now " + numbers(mine));
            }
            public void onPartitionsAssigned(Collection<TopicPartition> parts) {
                mine.addAll(parts);
                say(name, "assigned " + numbers(parts) + "  now " + numbers(mine));
            }
            public void onPartitionsLost(Collection<TopicPartition> parts) {
                mine.removeAll(parts);
                say(name, "lost     " + numbers(parts) + "  now " + numbers(mine));
            }
        });

        Thread main = Thread.currentThread();
        Runtime.getRuntime().addShutdownHook(new Thread(() -> {         // Ctrl-C: leave the group cleanly
            consumer.wakeup();
            try { main.join(); } catch (InterruptedException e) { }
        }));

        long second = System.currentTimeMillis() / 1000;
        int count = 0;
        Set<Integer> from = new TreeSet<>();
        try {
            while (true) {
                for (ConsumerRecord<String, String> r : consumer.poll(Duration.ofMillis(100))) {
                    count++;
                    from.add(r.partition());
                }
                long now = System.currentTimeMillis() / 1000;
                if (now != second) {                                    // one line per second, even when it read 0
                    say(name, "read " + count + " from " + from);
                    second = now;
                    count = 0;
                    from.clear();
                }
            }
        } catch (WakeupException e) {
            say(name, "leaving the group");
        } catch (Exception e) {                                          // e.g. a group that won't take this member
            say(name, "stopped: " + e);
        } finally {
            consumer.close();
        }
    }
}
