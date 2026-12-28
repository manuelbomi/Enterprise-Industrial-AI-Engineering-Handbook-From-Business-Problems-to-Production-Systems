// Run only in the local Spark shell from a temporary working directory.
// Demonstrates case classes, Dataset encoders, DataFrame expressions and scoped joins.
// No dependencies or data fetched from Internet. Spark shell provides spark.
import spark.implicits._
import org.apache.spark.sql.functions._

case class Reading(tenant: String, asset: String, at: Long, availableAt: Long, pressureBar: Double)
case class Decision(tenant: String, asset: String, decisionAt: Long)

try {
  val readings = Seq(
    Reading("A", "pump", 100L, 101L, 100.0),
    Reading("A", "pump", 120L, 250L, 150.0), // not known at the decision
    Reading("B", "pump", 100L, 101L, 999.0)
  ).toDS.as("r")
  val decisions = Seq(Decision("A", "pump", 150L), Decision("B", "pump", 150L)).toDS.as("d")
  // Include the full scoped key and both times. A Dataset is typed; its SQL
  // expressions are optimized by Spark rather than row-by-row Python UDFs.
  val result = decisions.join(readings,
    $"d.tenant" === $"r.tenant" && $"d.asset" === $"r.asset" &&
    $"r.at" <= $"d.decisionAt" && $"r.availableAt" <= $"d.decisionAt", "left")
    .groupBy($"d.tenant".as("tenant"))
    .agg(count($"r.at").as("samples"), avg($"r.pressureBar").as("mean"))
    .orderBy($"tenant").collect()
  require(result.length == 2 && result(0).getLong(1) == 1L && result(0).getDouble(2) == 100.0)
  require(result(1).getLong(1) == 1L && result(1).getDouble(2) == 999.0)
  println("SCALA_LAB_SUCCESS A=100.0 B=999.0")
} catch {
  case error: Throwable => error.printStackTrace(); System.exit(1)
}
