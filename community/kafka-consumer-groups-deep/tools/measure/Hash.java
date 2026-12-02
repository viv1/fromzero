import org.apache.kafka.common.utils.Utils;

public class Hash {
    public static void main(String[] args) {
        for (String group : args) {
            System.out.println(group + " -> __consumer_offsets partition " + Utils.abs(group.hashCode()) % 50);
        }
    }
}
