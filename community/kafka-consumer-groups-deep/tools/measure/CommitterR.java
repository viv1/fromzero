// CommitterR.java: Committer.java, except that a failed commit is printed ("commit failed, carrying on") and the loop goes on.
// ./run Committer.java <group> <name> <mode> <file> [work.ms=10] [commit.every=N] [revoke.commit=true] [config=value ...]
//   mode auto    enable.auto.commit=true: the client commits inside poll()
//        after   commitSync() after processing each batch      ("committed {...} in N ms")
//        before  commitSync() before processing each batch     ("committed {...} in N ms")
//        manual  commitSync(processed offsets) every commit.every records ("committed {...}")
//        async   commitAsync() after each batch                ("commitAsync sent", then "async commit done {...} after N ms")
//   revoke.commit=true  also commits what was processed, in onPartitionsRevoked ("committed on revoke {...}")
// Each record: sleeps work.ms, then appends "<partition> <offset>" to <file> (count.py counts repeats and gaps).
// A line "processed N" each second; "polled N" per non-empty poll; Ctrl-C (SIGINT) leaves the group.
// CommitterR.java is the same program, except that a failed commit is printed and the loop carries on.
import java.io.*;
import java.time.Duration;
import java.time.LocalTime;
import java.time.format.DateTimeFormatter;
import java.util.*;
import org.apache.kafka.clients.consumer.*;
import org.apache.kafka.common.TopicPartition;
import org.apache.kafka.common.errors.WakeupException;

public class CommitterR {
    static final boolean CARRY_ON = true;         // Committer: false
    static final DateTimeFormatter TIME = DateTimeFormatter.ofPattern("HH:mm:ss.SSS");
    static String name;

    static void say(String what) { System.out.println(LocalTime.now().format(TIME) + " " + name + " " + what); }

    static List<Integer> nums(Collection<TopicPartition> parts) {
        return parts.stream().map(TopicPartition::partition).sorted().toList();
    }

    static Map<Integer, Long> show(Map<TopicPartition, OffsetAndMetadata> offsets) {
        Map<Integer, Long> m = new TreeMap<>();
        offsets.forEach((tp, o) -> m.put(tp.partition(), o.offset()));
        return m;
    }

    static Map<Integer, Long> positions(KafkaConsumer<?, ?> c) {
        Map<Integer, Long> m = new TreeMap<>();
        for (TopicPartition tp : c.assignment()) m.put(tp.partition(), c.position(tp));
        return m;
    }

    public static void main(String[] args) throws Exception {
        String group = args[0], mode = args[2], file = args[3];
        name = args[1];
        long work = 10;
        int every = 0;
        boolean revokeCommit = false;
        Properties props = new Properties();
        props.put("bootstrap.servers", "kcg-1:9092,kcg-2:9092,kcg-3:9092");
        props.put("group.id", group);
        props.put("client.id", name);
        props.put("key.deserializer", "org.apache.kafka.common.serialization.StringDeserializer");
        props.put("value.deserializer", "org.apache.kafka.common.serialization.StringDeserializer");
        for (String a : Arrays.copyOfRange(args, 4, args.length)) {
            String[] kv = a.split("=", 2);
            switch (kv[0]) {
                case "work.ms" -> work = Long.parseLong(kv[1]);
                case "commit.every" -> every = Integer.parseInt(kv[1]);
                case "revoke.commit" -> revokeCommit = Boolean.parseBoolean(kv[1]);
                default -> props.put(kv[0], kv[1]);
            }
        }
        props.put("enable.auto.commit", String.valueOf(mode.equals("auto")));

        KafkaConsumer<String, String> c = new KafkaConsumer<>(props);
        Map<TopicPartition, OffsetAndMetadata> pending = new HashMap<>();   // processed, not yet committed (manual)
        final boolean onRevoke = revokeCommit;
        c.subscribe(List.of("orders"), new ConsumerRebalanceListener() {
            public void onPartitionsRevoked(Collection<TopicPartition> parts) {
                if (onRevoke && !pending.isEmpty()) {
                    Map<TopicPartition, OffsetAndMetadata> mine = new HashMap<>();
                    for (TopicPartition tp : parts) if (pending.containsKey(tp)) mine.put(tp, pending.remove(tp));
                    if (!mine.isEmpty()) { c.commitSync(mine); say("committed on revoke " + show(mine)); }
                }
                parts.forEach(pending::remove);              // no longer ours: never commit them later
                say("revoked  " + nums(parts));
            }
            public void onPartitionsLost(Collection<TopicPartition> parts) {
                parts.forEach(pending::remove);
                say("lost     " + nums(parts));
            }
            public void onPartitionsAssigned(Collection<TopicPartition> parts) {
                Map<TopicPartition, OffsetAndMetadata> got = c.committed(new HashSet<>(parts));
                Map<Integer, Object> m = new TreeMap<>();
                for (TopicPartition tp : parts) {
                    OffsetAndMetadata o = got.get(tp);
                    m.put(tp.partition(), o == null ? "none" : o.offset());
                }
                say("assigned " + nums(parts) + "  committed " + m);
            }
        });

        Thread main = Thread.currentThread();
        Runtime.getRuntime().addShutdownHook(new Thread(() -> {
            c.wakeup();
            try { main.join(); } catch (InterruptedException e) { }
        }));

        long second = System.currentTimeMillis() / 1000;
        int count = 0, sinceCommit = 0;
        try (PrintWriter out = new PrintWriter(new FileWriter(file, true))) {
            while (true) {
                ConsumerRecords<String, String> batch = c.poll(Duration.ofMillis(100));
                if (!batch.isEmpty()) {
                    say("polled " + batch.count());
                    if (mode.equals("before")) commitSync(c);
                    for (ConsumerRecord<String, String> r : batch) {
                        Thread.sleep(work);
                        out.println(r.partition() + " " + r.offset());
                        out.flush();
                        count++;
                        pending.put(new TopicPartition(r.topic(), r.partition()), new OffsetAndMetadata(r.offset() + 1));
                        if (mode.equals("manual") && every > 0 && ++sinceCommit >= every) {
                            Map<TopicPartition, OffsetAndMetadata> now = new HashMap<>(pending);
                            try {
                                c.commitSync(now);
                                say("committed " + show(now));
                                pending.clear();
                            } catch (CommitFailedException e) {
                                if (!CARRY_ON) throw e;
                                say("commit failed, carrying on: " + e);
                            }
                            sinceCommit = 0;
                        }
                    }
                    if (mode.equals("after")) commitSync(c);
                    if (mode.equals("async")) {
                        long t = System.currentTimeMillis();
                        c.commitAsync((offsets, e) -> {
                            long ms = System.currentTimeMillis() - t;
                            say(e == null ? "async commit done " + show(offsets) + " after " + ms + " ms"
                                          : "async commit FAILED after " + ms + " ms: " + e);
                        });
                        say("commitAsync sent");
                    }
                    if (!mode.equals("manual")) pending.clear();
                }
                long now = System.currentTimeMillis() / 1000;
                if (now != second) { say("processed " + count); second = now; count = 0; }
            }
        } catch (WakeupException e) {
            say("leaving the group");
        } catch (Exception e) {
            say("stopped: " + e);
        } finally {
            c.close();
        }
    }

    static void commitSync(KafkaConsumer<?, ?> c) {
        long t = System.currentTimeMillis();
        try {
            c.commitSync();
            say("committed " + positions(c) + " in " + (System.currentTimeMillis() - t) + " ms");
        } catch (CommitFailedException e) {
            if (!CARRY_ON) throw e;
            say("commit failed, carrying on: " + e);
        }
    }
}
