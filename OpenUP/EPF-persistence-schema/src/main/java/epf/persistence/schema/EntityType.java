package epf.persistence.schema;

public class EntityType extends IdentifiableType {

	/**
	 * 
	 */
	private static final long serialVersionUID = 1L;
	
	private String name;
	private BindableType bindableType;
	private String bindableJavaType;
	private Table table;
	
	public String getName() {
		return name;
	}
	public void setName(String name) {
		this.name = name;
	}
	public BindableType getBindableType() {
		return bindableType;
	}
	public void setBindableType(BindableType bindableType) {
		this.bindableType = bindableType;
	}
	public String getBindableJavaType() {
		return bindableJavaType;
	}
	public void setBindableJavaType(String bindableJavaType) {
		this.bindableJavaType = bindableJavaType;
	}
	public Table getTable() {
		return table;
	}
	public void setTable(Table table) {
		this.table = table;
	}

}
